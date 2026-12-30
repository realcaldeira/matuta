use std::ffi::{CString, c_void};
use std::io::{self, BufRead, BufReader, Read, Write};
use std::time::Instant;

type Handle = *mut c_void;
const MAX_DRAFT: u32 = 5;
const MAX_COPY: u32 = 15;
const BATCH: u32 = 256;

#[link(name = "Accelerate", kind = "framework")]
unsafe extern "C" {
    fn vDSP_maxv(values: *const f32, stride: isize, maximum: *mut f32, count: usize);
    fn vDSP_maxvi(
        values: *const f32,
        stride: isize,
        maximum: *mut f32,
        index: *mut usize,
        count: usize,
    );
}

unsafe extern "C" {
    fn begin_draft() -> u32;
    fn end_draft(priority: u32);
    fn llama_backend_init();
    fn compatible_tokens(target: Handle, draft: Handle) -> bool;
    fn open_weights(path: *const i8) -> Handle;
    fn open_mtp_context(model: Handle, target: Handle) -> Handle;
    fn mtp_step(draft: Handle, batch: Handle, source: Handle, row: i32, token: i32, position: i32) -> i32;
    fn open_context(
        model: Handle,
        rollback: u32,
        helper: bool,
        capacity: u32,
        batch: u32,
        kv_q8: bool,
    ) -> Handle;
    fn llama_memory_seq_cp(mem: Handle, src: i32, dst: i32, start: i32, end: i32);
    fn llama_memory_seq_rm(mem: Handle, id: i32, start: i32, end: i32) -> bool;
    fn process_tokens(
        ctx: Handle,
        batch: Handle,
        tokens: *const i32,
        count: i32,
        pos: i32,
        verify: bool,
        last: bool,
    ) -> i32;
    fn llama_batch_ext_init(ctx: Handle) -> Handle;
    fn llama_batch_ext_free(batch: Handle);
    fn open_sampler(
        model: Handle,
        temperature: f32,
        top_k: i32,
        top_p: f32,
        min_p: f32,
        presence: f32,
        seed: u32,
    ) -> Handle;
    fn open_grammar(model: Handle, rules: *const i8) -> Handle;
    fn pick_token(
        ctx: Handle,
        row: i32,
        chain: Handle,
        grammar: Handle,
        candidates: *mut Candidate,
        margin: f32,
    ) -> i32;
    fn llama_sampler_accept(sampler: Handle, token: i32);
    fn llama_sampler_free(sampler: Handle);
    fn same_library() -> bool;
    fn watch_cancel();
    fn reset_cancel();
    fn cancelled() -> bool;
    fn wait_input(seconds: i32) -> bool;
    fn llama_state_seq_get_size(ctx: Handle, id: i32) -> usize;
    fn llama_state_seq_get_data(ctx: Handle, dst: *mut u8, size: usize, id: i32) -> usize;
    fn llama_state_seq_set_data(ctx: Handle, src: *const u8, size: usize, id: i32) -> usize;
    fn llama_model_get_vocab(model: Handle) -> Handle;
    fn llama_tokenize(
        vocab: Handle,
        text: *const u8,
        len: i32,
        tokens: *mut i32,
        max: i32,
        add: bool,
        parse: bool,
    ) -> i32;
    fn llama_get_memory(ctx: Handle) -> Handle;
    fn llama_memory_clear(mem: Handle, data: bool);
    fn llama_vocab_n_tokens(vocab: Handle) -> i32;
    fn llama_get_logits_ith(ctx: Handle, index: i32) -> *const f32;
    fn llama_vocab_is_eog(vocab: Handle, token: i32) -> bool;
    fn llama_token_to_piece(
        vocab: Handle,
        token: i32,
        buf: *mut u8,
        len: i32,
        strip: i32,
        special: bool,
    ) -> i32;
    fn llama_free(ctx: Handle);
    fn llama_model_free(model: Handle);
    fn llama_backend_free();
}

/// Same layout as `llama_token_data`.
#[repr(C)]
#[derive(Clone, Copy)]
struct Candidate {
    id: i32,
    logit: f32,
    p: f32,
}

#[derive(Debug, PartialEq)]
enum Stop {
    Overflow,
    Cancelled,
}

struct Stats {
    reason: &'static str,
    inputs: usize,
    reused: usize,
    prefill: f64,
    seconds: f64,
    proposed: usize,
    accepted: usize,
    helper_proposed: usize,
    helper_accepted: usize,
}

/// Samplers for one answer, in the same order as llama-server: penalties, top-k, top-p, min-p, temperature, seed.
struct Sampler {
    chain: Handle,
    grammar: Handle,
    candidates: Vec<Candidate>,
    margin: f32,
}

impl Sampler {
    fn accept(&self, token: i32) {
        unsafe {
            llama_sampler_accept(self.chain, token);
        }
    }
}

impl Drop for Sampler {
    fn drop(&mut self) {
        unsafe {
            llama_sampler_free(self.chain);
            if !self.grammar.is_null() {
                llama_sampler_free(self.grammar);
            }
        }
    }
}

#[derive(Default)]
struct Checkpoint {
    prefix: Vec<i32>,
    state: Vec<u8>,
    continuation: Vec<i32>,
}

/// Text to copy: the same answer given before, or what followed the last time the final `n` tokens appeared.
fn draft<'a>(history: &[i32], previous: &'a [i32], current: &'a [i32], n: usize) -> &'a [i32] {
    if previous.starts_with(history) && previous.len() > history.len() {
        return &previous[history.len()..];
    }
    if current.len() < 2 * n {
        return &[];
    }
    let suffix = &current[current.len() - n..];
    if let Some(i) = current[..current.len() - n]
        .windows(n)
        .rposition(|w| w == suffix)
    {
        return &current[i + n..];
    }
    &[]
}

fn chat_prompt(request: &str, plain: bool) -> String {
    let system = if plain {
        String::new()
    } else {
        let text = include_str!("../menu/Modelfile.codigo")
            .split("SYSTEM \"\"\"")
            .nth(1)
            .unwrap()
            .split("\"\"\"")
            .next()
            .unwrap();
        format!("<|turn>system\n{text}<turn|>\n")
    };
    format!(
        "{system}<|turn>user\n{request}<turn|>\n<|turn>model\n<|channel>thought\n<channel|>"
    )
}

struct Backend;

impl Drop for Backend {
    fn drop(&mut self) {
        unsafe {
            llama_backend_free();
        }
    }
}

/// Sets the draft size from recent acceptance, and pauses drafting for a few tokens when it does not pay off.
#[derive(Default)]
struct DraftBudget {
    proposed: f64,
    accepted: f64,
    resume: usize,
}

impl DraftBudget {
    const PAUSE: usize = 8;

    fn width(&mut self, position: usize) -> usize {
        if position < self.resume {
            return 0;
        }
        if self.proposed < 3.0 {
            return 3;
        }
        match self.accepted / self.proposed {
            rate if rate >= 0.7 => MAX_DRAFT as usize,
            rate if rate >= 0.5 => 3,
            rate if rate >= 0.35 => 2,
            _ => {
                *self = Self {
                    resume: position + Self::PAUSE,
                    ..Self::default()
                };
                0
            }
        }
    }

    fn record(&mut self, proposed: usize, accepted: usize) {
        self.proposed = self.proposed * 0.8 + proposed as f64;
        self.accepted = self.accepted * 0.8 + accepted as f64;
    }
}

/// How long a repeated stretch has to be before the text after it is copied. Grows when copies turn out wrong.
struct CopyBudget {
    suffix: usize,
}

impl Default for CopyBudget {
    fn default() -> Self {
        Self { suffix: Self::SHORTEST }
    }
}

impl CopyBudget {
    const SHORTEST: usize = 6;
    const LONGEST: usize = 48;

    fn record(&mut self, copied: usize, accepted: usize) {
        if accepted == copied {
            self.suffix = (self.suffix / 2).max(Self::SHORTEST);
        } else if accepted * 2 < copied {
            self.suffix = (self.suffix * 2).min(Self::LONGEST);
        }
    }
}

fn context_capacity(required: usize) -> usize {
    if required <= 4096 {
        required.max(1).div_ceil(512) * 512
    } else {
        required.next_power_of_two()
    }
}

fn common_prefix_len(a: &[i32], b: &[i32]) -> usize {
    a.iter().zip(b.iter()).take_while(|(x, y)| x == y).count()
}

fn thought_limit(limit: usize) -> usize {
    let reserve = (limit / 3).min(512);
    limit.saturating_sub(reserve).min(2048)
}

/// Detects 3 consecutive repetitions of any 8..=48-token block at the tail of the thought trace.
fn has_thought_loop(tokens: &[i32]) -> bool {
    let max_period = (tokens.len() / 3).min(48);
    for period in 8..=max_period {
        let n = tokens.len();
        let c = &tokens[n - period..n];
        let b = &tokens[n - 2 * period..n - period];
        let a = &tokens[n - 3 * period..n - 2 * period];
        if a == b && b == c {
            return true;
        }
    }
    false
}

fn opens_thought(tail: &str) -> bool {
    tail.contains("<|channel>thought\n") && !tail.contains("<channel|>")
}

fn can_trim_live_swa(live_peak: usize, live_common: usize) -> bool {
    live_peak <= 1024 || live_peak.saturating_sub(live_common) <= 64
}

fn shared_prefix_length(tokens: &[i32], user_marker: &[i32]) -> usize {
    let fallback = tokens.len().min(128);
    if user_marker.is_empty() {
        return fallback;
    }
    tokens.windows(user_marker.len())
        .position(|part| part == user_marker)
        .map_or(fallback, |index| (index + user_marker.len()).min(512))
}

#[derive(Clone, Copy, PartialEq)]
enum KvMode {
    Auto,
    Q8,
    F16,
}

impl KvMode {
    fn uses_q8(self, capacity: usize) -> bool {
        match self {
            Self::Auto => capacity > 4096,
            Self::Q8 => true,
            Self::F16 => false,
        }
    }
}

struct Engine {
    capacity: usize,
    rollback: u32,
    helper: bool,
    kv_mode: KvMode,
    active_q8: bool,
    batch: Handle,
    cache: Vec<Checkpoint>,
    live: Vec<i32>,
    live_peak: usize,
    user_marker: Vec<i32>,
    mtp: Option<Box<Engine>>,
    model: Handle,
    ctx: Handle,
    vocab_size: usize,
}

impl Drop for Engine {
    fn drop(&mut self) {
        self.mtp.take();
        unsafe {
            if !self.batch.is_null() {
                llama_batch_ext_free(self.batch);
            }
            if !self.ctx.is_null() {
                llama_free(self.ctx);
            }
            if !self.model.is_null() {
                llama_model_free(self.model);
            }
        }
    }
}

impl Engine {
    fn load(path: CString, rollback: u32, helper: bool, kv_mode: KvMode) -> Self {
        unsafe {
            let mut engine = Self {
                capacity: 0,
                rollback,
                helper,
                kv_mode,
                active_q8: false,
                batch: std::ptr::null_mut(),
                cache: Vec::new(),
                live: Vec::new(),
                live_peak: 0,
                user_marker: Vec::new(),
                mtp: None,
                model: open_weights(path.as_ptr()),
                ctx: std::ptr::null_mut(),
                vocab_size: 0,
            };
            assert!(!engine.model.is_null(), "Check GGUF path and Metal support");
            if !helper {
                engine.user_marker = engine.tokenize("<|turn>user\n", false);
            }
            engine.vocab_size = llama_vocab_n_tokens(llama_model_get_vocab(engine.model))
                .try_into()
                .unwrap();
            assert!(engine.vocab_size > 0);
            engine
        }
    }
    fn reserve_context(&mut self, required: usize) {
        let capacity = context_capacity(required);
        let use_q8 = self.kv_mode.uses_q8(capacity);
        if self.capacity >= capacity
            && self.active_q8 == use_q8
            && (self.capacity <= 4096 || self.capacity <= capacity * 2)
        {
            return;
        }
        // Checkpoints from another KV precision cannot be restored into the new context.
        if self.active_q8 != use_q8 {
            self.cache.clear();
        }
        self.live.clear();
        self.live_peak = 0;
        if let Some(assistant) = self.mtp.as_mut() {
            assistant.release_mtp();
        }
        unsafe {
            if !self.batch.is_null() {
                llama_batch_ext_free(self.batch);
                self.batch = std::ptr::null_mut();
            }
            if !self.ctx.is_null() {
                llama_free(self.ctx);
            }
            self.ctx = open_context(
                self.model,
                self.rollback,
                self.helper,
                capacity as u32,
                BATCH,
                use_q8,
            );
            assert!(!self.ctx.is_null(), "Failed to allocate context");
            self.batch = llama_batch_ext_init(self.ctx);
            assert!(!self.batch.is_null());
        }
        self.capacity = capacity;
        self.active_q8 = use_q8;
        if let Some(assistant) = self.mtp.as_mut() {
            unsafe {
                assistant.ctx = open_mtp_context(assistant.model, self.ctx);
                assert!(!assistant.ctx.is_null(), "Incompatible Gemma MTP assistant");
                assistant.batch = llama_batch_ext_init(assistant.ctx);
                assert!(!assistant.batch.is_null());
            }
        }
    }

    fn release_mtp(&mut self) {
        unsafe {
            if !self.batch.is_null() {
                llama_batch_ext_free(self.batch);
                self.batch = std::ptr::null_mut();
            }
            if !self.ctx.is_null() {
                llama_free(self.ctx);
                self.ctx = std::ptr::null_mut();
            }
        }
    }

    fn propose_mtp(&self, target: Handle, row: i32, position: usize, batch: &mut [i32]) -> Result<usize, Stop> {
        for i in 1..batch.len() {
            let (source, index) = if i == 1 { (target, row) } else { (self.ctx, 0) };
            unsafe {
                if cancelled() {
                    return Err(Stop::Cancelled);
                }
                if mtp_step(self.ctx, self.batch, source, index, batch[i - 1], position as i32) != 0 {
                    return Ok(0);
                }
            }
            batch[i] = self.greedy(0);
            if i + 1 < batch.len() && self.margin(0, batch[i]) < 0.6 {
                return Ok(i);
            }
        }
        Ok(batch.len() - 1)
    }

    fn greedy(&self, row: i32) -> i32 {
        unsafe {
            let logits = llama_get_logits_ith(self.ctx, row);
            assert!(!logits.is_null());
            let mut maximum = 0.0;
            let mut index = 0;
            vDSP_maxvi(logits, 1, &mut maximum, &mut index, self.vocab_size);
            assert!(maximum.is_finite() && index < self.vocab_size);
            index as i32
        }
    }

    fn next(&self, row: i32, sampler: &mut Option<Sampler>) -> i32 {
        match sampler {
            None => self.greedy(row),
            Some(s) => unsafe {
                pick_token(self.ctx, row, s.chain, s.grammar, s.candidates.as_mut_ptr(), s.margin)
            },
        }
    }

    fn sampler(&self, request: &Request) -> Option<Sampler> {
        if request.temperature <= 0.0 && request.presence == 0.0 && request.grammar.is_empty() {
            return None;
        }
        unsafe {
            let grammar = if request.grammar.is_empty() {
                std::ptr::null_mut()
            } else {
                let rules = CString::new(request.grammar.as_str()).unwrap();
                let grammar = open_grammar(self.model, rules.as_ptr());
                assert!(!grammar.is_null(), "Invalid grammar");
                grammar
            };
            let chain = open_sampler(
                self.model,
                request.temperature,
                request.top_k,
                request.top_p,
                request.min_p,
                request.presence,
                request.seed,
            );
            assert!(!chain.is_null());
            let empty = Candidate {
                id: 0,
                logit: 0.0,
                p: 0.0,
            };
            let margin = if request.temperature > 0.0 {
                20.0 * request.temperature.max(1.0) + request.presence.abs()
            } else {
                0.0
            };
            Some(Sampler {
                chain,
                grammar,
                candidates: vec![empty; self.vocab_size],
                margin,
            })
        }
    }

    fn tokenize(&self, text: &str, start: bool) -> Vec<i32> {
        if text.is_empty() {
            return Vec::new();
        }
        let mut tokens = vec![0; text.len() + 8];
        let count = unsafe {
            llama_tokenize(
                llama_model_get_vocab(self.model),
                text.as_ptr(),
                text.len().try_into().unwrap(),
                tokens.as_mut_ptr(),
                tokens.len() as i32,
                start,
                true,
            )
        };
        tokens.truncate(count.try_into().expect("Tokenization failed"));
        tokens
    }

    fn text(&self, tokens: &[i32]) -> Vec<u8> {
        let mut output = Vec::new();
        let mut piece = [0u8; 4096];
        for &token in tokens {
            unsafe {
                let vocab = llama_model_get_vocab(self.model);
                let len = llama_token_to_piece(vocab, token, piece.as_mut_ptr(), 4096, 0, false);
                assert!(len >= 0);
                output.extend_from_slice(&piece[..len as usize]);
            }
        }
        output
    }

    fn margin(&self, row: i32, token: i32) -> f32 {
        let index = token as usize;
        unsafe {
            let logits = llama_get_logits_ith(self.ctx, row);
            assert!(!logits.is_null() && index < self.vocab_size);
            let mut left = f32::NEG_INFINITY;
            let mut right = f32::NEG_INFINITY;
            if index > 0 {
                vDSP_maxv(logits, 1, &mut left, index);
            }
            if index + 1 < self.vocab_size {
                vDSP_maxv(
                    logits.add(index + 1),
                    1,
                    &mut right,
                    self.vocab_size - index - 1,
                );
            }
            *logits.add(index) - left.max(right)
        }
    }

    fn confident(&self, token: i32) -> bool {
        self.margin(-1, token) >= 1.5
    }

    fn process(&self, tokens: &[i32], offset: usize, verify: bool) -> Result<(), Stop> {
        let size = BATCH as usize;
        for (i, chunk) in tokens.chunks(size).enumerate() {
            unsafe {
                if cancelled() {
                    return Err(Stop::Cancelled);
                }
                assert_eq!(
                    process_tokens(
                        self.ctx,
                        self.batch,
                        chunk.as_ptr(),
                        chunk.len() as i32,
                        (offset + size * i) as i32,
                        verify,
                        (i + 1) * size >= tokens.len()
                    ),
                    0
                );
            }
        }
        Ok(())
    }

    fn restore(&mut self, checkpoint: &Checkpoint) {
        unsafe {
            llama_memory_clear(llama_get_memory(self.ctx), false);
            let state = &checkpoint.state;
            assert_eq!(
                llama_state_seq_set_data(self.ctx, state.as_ptr(), state.len(), 0,),
                state.len()
            );
        }
        self.live.clear();
        self.live.extend_from_slice(&checkpoint.prefix);
        self.live_peak = self.live.len();
    }

    fn copy_sequence(&self, src: i32, dst: i32) {
        unsafe {
            let mem = llama_get_memory(self.ctx);
            assert!(llama_memory_seq_rm(mem, dst, -1, -1));
            llama_memory_seq_cp(mem, src, dst, -1, -1);
        }
    }

    fn snapshot(&self, checkpoint: &mut Checkpoint) {
        let state = &mut checkpoint.state;
        unsafe {
            let size = llama_state_seq_get_size(self.ctx, 0);
            assert!(size > 0);
            if size > state.capacity() {
                state.reserve_exact(size - state.len());
            }
            state.resize(size, 0);
            let written = llama_state_seq_get_data(self.ctx, state.as_mut_ptr(), size, 0);
            assert!(written > 0 && written <= size);
            state.truncate(written);
        }
    }

    fn save(&mut self, prefix: &[i32]) -> Checkpoint {
        let mut entry = if self.cache.len() >= 3 {
            self.cache.remove(1)
        } else {
            Checkpoint::default()
        };
        entry.prefix.clear();
        entry.prefix.extend_from_slice(prefix);
        entry.continuation.clear();
        self.snapshot(&mut entry);
        entry
    }

    fn prepare(&mut self, prefix: &[i32]) -> Result<(Checkpoint, usize), Stop> {
        let live_common = common_prefix_len(&self.live, prefix);
        let best_cache = self
            .cache
            .iter()
            .filter(|e| prefix.starts_with(&e.prefix))
            .max_by_key(|e| e.prefix.len())
            .map_or(0, |e| e.prefix.len());
        if live_common > 0
            && live_common >= best_cache
            && can_trim_live_swa(self.live_peak, live_common)
        {
            let trimmed = self.live.len() == live_common
                || unsafe { llama_memory_seq_rm(llama_get_memory(self.ctx), 0, live_common as i32, -1) };
            if trimmed {
                self.live.truncate(live_common);
                if live_common == prefix.len() {
                    if let Some(i) = self.cache.iter().position(|entry| entry.prefix == prefix) {
                        return Ok((self.cache.remove(i), prefix.len()));
                    }
                    return Ok((self.save(prefix), prefix.len()));
                }
                if let Err(err) = self.process(&prefix[live_common..], live_common, false) {
                    self.live.clear();
                    self.live_peak = 0;
                    return Err(err);
                }
                self.live.extend_from_slice(&prefix[live_common..]);
                self.live_peak = self.live_peak.max(self.live.len());
                return Ok((self.save(prefix), live_common));
            }
        }
        if let Some(i) = self.cache.iter().position(|entry| entry.prefix == prefix) {
            let entry = self.cache.remove(i);
            self.restore(&entry);
            return Ok((entry, prefix.len()));
        }
        let (offset, reused) = if let Some(i) = self
            .cache
            .iter()
            .enumerate()
            .filter(|(_, e)| prefix.starts_with(&e.prefix))
            .max_by_key(|(_, e)| e.prefix.len())
            .map(|(i, _)| i)
        {
            let entry_len = self.cache[i].prefix.len();
            unsafe {
                llama_memory_clear(llama_get_memory(self.ctx), false);
                let state = &self.cache[i].state;
                assert_eq!(
                    llama_state_seq_set_data(self.ctx, state.as_ptr(), state.len(), 0),
                    state.len()
                );
            }
            self.live.clear();
            self.live.extend_from_slice(&self.cache[i].prefix);
            self.live_peak = self.live.len();
            (entry_len, entry_len)
        } else {
            unsafe {
                llama_memory_clear(llama_get_memory(self.ctx), false);
            }
            self.live.clear();
            self.live_peak = 0;
            let n = shared_prefix_length(prefix, &self.user_marker);
            if let Err(err) = self.process(&prefix[..n], 0, false) {
                self.live.clear();
                self.live_peak = 0;
                return Err(err);
            }
            self.live.extend_from_slice(&prefix[..n]);
            self.live_peak = self.live.len();
            self.cache.clear();
            let common = self.save(&prefix[..n]);
            if n == prefix.len() {
                return Ok((common, 0));
            }
            self.cache.push(common);
            (n, 0)
        };
        if let Err(err) = self.process(&prefix[offset..], offset, false) {
            self.live.clear();
            self.live_peak = 0;
            return Err(err);
        }
        self.live.extend_from_slice(&prefix[offset..]);
        self.live_peak = self.live_peak.max(self.live.len());
        Ok((self.save(prefix), reused))
    }

    /// Writes one answer. `emit` receives the text as it comes out.
    fn generate(
        &mut self,
        request: &Request,
        helper: Option<&mut Engine>,
        emit: &mut dyn FnMut(&[u8]),
    ) -> Result<Stats, Stop> {
        let mut tokens = self.tokenize(&request.stable, true);
        let stable = tokens.len();
        tokens.extend(self.tokenize(&request.tail, false));
        let count = tokens.len();
        if count == 0 || count >= request.context {
            return Err(Stop::Overflow);
        }
        let limit = request.limit.min(request.context - count);
        let required = count + limit;
        self.reserve_context(required);
        let start = Instant::now();
        // The next question repeats the prompt only up to the answer header, so the checkpoint stops there.
        let base = stable.min(count - 1);
        let priority = unsafe { begin_draft() };
        let prepared = self.prepare(&tokens[..base]);
        unsafe { end_draft(priority) };
        let (mut checkpoint, reused) = prepared?;
        let previous = std::mem::take(&mut checkpoint.continuation);
        let mut stats = Stats {
            reason: "cancel",
            inputs: count,
            reused,
            prefill: 0.0,
            seconds: 0.0,
            proposed: 0,
            accepted: 0,
            helper_proposed: 0,
            helper_accepted: 0,
        };
        let result = self.answer(
            request,
            limit,
            required,
            &checkpoint,
            &previous,
            &mut tokens,
            helper,
            emit,
            &mut stats,
            start,
        );
        checkpoint.continuation = tokens.split_off(count);
        self.cache.push(checkpoint);
        while self.cache.len() > 1 && self.cache.iter().map(|entry| entry.state.capacity()).sum::<usize>() > 384 * 1024 * 1024 {
            self.cache.remove(if self.cache.len() > 2 { 1 } else { 0 });
        }
        match result {
            Err(Stop::Overflow) => {
                self.live.clear();
                self.live_peak = 0;
                return Err(Stop::Overflow);
            }
            Err(Stop::Cancelled) => {
                self.live.clear();
                self.live_peak = 0;
                stats.reason = "cancel";
            }
            Ok(reason) => stats.reason = reason,
        }
        stats.seconds = start.elapsed().as_secs_f64() - stats.prefill;
        Ok(stats)
    }

    #[allow(clippy::too_many_arguments)]
    fn answer(
        &mut self,
        request: &Request,
        limit: usize,
        required: usize,
        checkpoint: &Checkpoint,
        previous: &[i32],
        tokens: &mut Vec<i32>,
        mut helper: Option<&mut Engine>,
        emit: &mut dyn FnMut(&[u8]),
        stats: &mut Stats,
        start: Instant,
    ) -> Result<&'static str, Stop> {
        let count = tokens.len();
        let base = checkpoint.prefix.len();
        let vocab = unsafe { llama_model_get_vocab(self.model) };
        let stop = self.tokenize("<|turn>", false);
        let close_thought = {
            let ids = self.tokenize("<channel|>", false);
            if ids.len() == 1 { Some(ids[0]) } else { None }
        };
        let mut in_thought = opens_thought(&request.tail) && close_thought.is_some();
        let max_thought = thought_limit(limit);
        let ends =
            |token| unsafe { llama_vocab_is_eog(vocab, token) } || (stop.len() == 1 && stop[0] == token);
        let mut sampler = self.sampler(request);
        if let Some(s) = &sampler {
            for &token in &tokens[count.saturating_sub(64)..] {
                s.accept(token);
            }
        }
        self.process(&tokens[base..], base, false)?;
        self.live.truncate(base);
        self.live.extend_from_slice(&tokens[base..]);
        self.live_peak = self.live_peak.max(self.live.len());
        let mut next = self.next(-1, &mut sampler);
        stats.prefill = start.elapsed().as_secs_f64();
        let mut shown = count;
        let mut rejected = false;
        let mut helper_pos = 0;
        let mut state_row = -1;
        let mut budget = DraftBudget::default();
        let mut copying = CopyBudget::default();
        if let Some(small) = helper.as_mut() {
            small.reserve_context(required);
        }
        while tokens.len() - count < limit && !ends(next) {
            tokens.push(next);
            if in_thought && Some(next) == close_thought {
                in_thought = false;
            }
            emit(&self.text(&tokens[shown..]));
            shown = tokens.len();
            if unsafe { cancelled() } {
                return Err(Stop::Cancelled);
            }
            let history = &tokens[count..];
            let remaining = limit - history.len();
            if remaining == 0 {
                break;
            }
            let pos = tokens.len() - 1;
            let mut batch = [0; 1 + MAX_COPY as usize];
            batch[0] = next;
            if in_thought && (history.len() >= max_thought || has_thought_loop(history)) {
                self.process(&batch[..1], pos, false)?;
                self.live.truncate(pos);
                self.live.push(batch[0]);
                self.live_peak = self.live_peak.max(self.live.len());
                next = close_thought.unwrap();
                if let Some(s) = &sampler {
                    s.accept(next);
                }
                in_thought = false;
                state_row = -1;
                continue;
            }
            let guesses = match &helper {
                Some(_) => draft(history, previous, tokens, 12),
                None if rejected && self.mtp.is_none() => &[],
                None => draft(history, previous, tokens, copying.suffix),
            };
            let raw_copied = guesses.len().min(MAX_COPY as usize).min(remaining);
            let copied = if self.mtp.is_some() && raw_copied < 3 { 0 } else { raw_copied };
            batch[1..1 + copied].copy_from_slice(&guesses[..copied]);
            let width = if copied > 0 {
                0
            } else {
                budget.width(tokens.len()).min(remaining)
            };
            let accepted_before = stats.helper_accepted;
            let total_before = stats.accepted;
            let mut assisted = helper.is_some() && width > 0;
            let n = if let Some(small) = helper.as_mut().filter(|_| width > 0) {
                let priority = unsafe { begin_draft() };
                if helper_pos == 0 {
                    // As in the main model, what was read in the last question is not read again.
                    let (entry, _) = small.prepare(&tokens[..base])?;
                    small.cache.push(entry);
                    helper_pos = base;
                }
                let used = small.propose(&tokens[helper_pos..], helper_pos, width, &mut batch);
                unsafe { end_draft(priority) };
                let used = used?;
                helper_pos = pos + used;
                stats.helper_proposed += used;
                used
            } else if let Some(assistant) = self.mtp.as_ref().filter(|_| width > 0) {
                let used = assistant.propose_mtp(self.ctx, state_row, pos, &mut batch[..=width])?;
                assisted = used > 0;
                stats.helper_proposed += used;
                used
            } else {
                copied
            };
            self.process(&batch[..1 + n], pos, n > 0)?;
            self.live.truncate(pos);
            self.live.extend_from_slice(&batch[..1 + n]);
            self.live_peak = self.live_peak.max(self.live.len());
            stats.proposed += n;
            for j in 0..=n {
                state_row = if n > 0 { j as i32 } else { -1 };
                next = self.next(state_row, &mut sampler);
                if j == n {
                    break;
                }
                if next != batch[j + 1] || ends(next) {
                    rejected = true;
                    if !ends(next) {
                        if assisted && helper_pos > tokens.len() {
                            helper.as_ref().unwrap().copy_sequence(1, 0);
                            helper_pos = pos + 1;
                        }
                        let kept = tokens.len() as i32;
                        let undone = (self.mtp.is_some() || n <= self.rollback as usize)
                            && unsafe {
                                llama_memory_seq_rm(llama_get_memory(self.ctx), 0, kept, -1)
                            };
                        if undone {
                            self.live.truncate(kept as usize);
                        } else {
                            self.restore(checkpoint);
                            self.process(&tokens[base..], base, false)?;
                            self.live.truncate(base);
                            self.live.extend_from_slice(&tokens[base..]);
                            self.live_peak = self.live_peak.max(self.live.len());
                            state_row = -1;
                        }
                    }
                    break;
                }
                if assisted {
                    stats.helper_accepted += 1;
                }
                stats.accepted += 1;
                tokens.push(next);
                if in_thought && Some(next) == close_thought {
                    in_thought = false;
                }
            }
            if assisted {
                budget.record(n, stats.helper_accepted - accepted_before);
            } else if copied > 0 {
                copying.record(copied, stats.accepted - total_before);
            }
        }
        emit(&self.text(&tokens[shown..]));
        Ok(if tokens.len() - count >= limit {
            "length"
        } else {
            "stop"
        })
    }

    /// Reads the pending tokens and fills `batch[1..]` with up to `width` guesses. Returns how many.
    fn propose(
        &self,
        pending: &[i32],
        offset: usize,
        width: usize,
        batch: &mut [i32],
    ) -> Result<usize, Stop> {
        let pos = offset + pending.len() - 1;
        self.process(pending, offset, false)?;
        batch[1] = self.greedy(-1);
        let mut used = 1;
        while used < width && self.confident(batch[used]) {
            if used == 1 {
                self.copy_sequence(0, 1);
            }
            self.process(&batch[used..used + 1], pos + used, false)?;
            used += 1;
            batch[used] = self.greedy(-1);
        }
        Ok(used)
    }
}

/// One answer to write. `stable` is the part of the prompt that the next question repeats.
#[derive(Debug, Default, PartialEq)]
struct Request {
    limit: usize,
    context: usize,
    temperature: f32,
    top_k: i32,
    top_p: f32,
    min_p: f32,
    presence: f32,
    seed: u32,
    stable: String,
    tail: String,
    grammar: String,
}

impl Request {
    /// Header with 11 numbers, then the bytes of the two prompt parts and of the grammar.
    fn read(header: &str, input: &mut impl Read) -> Option<Self> {
        let f: Vec<&str> = header.split_whitespace().collect();
        if f.len() != 11 {
            return None;
        }
        let mut text = |size: &str| {
            let mut bytes = vec![0; size.parse().ok()?];
            input.read_exact(&mut bytes).ok()?;
            String::from_utf8(bytes).ok()
        };
        Some(Self {
            limit: f[0].parse().ok()?,
            context: f[1].parse().ok()?,
            temperature: f[2].parse().ok()?,
            top_k: f[3].parse().ok()?,
            top_p: f[4].parse().ok()?,
            min_p: f[5].parse().ok()?,
            presence: f[6].parse().ok()?,
            seed: f[7].parse().ok()?,
            stable: text(f[8])?,
            tail: text(f[9])?,
            grammar: text(f[10])?,
        })
    }
}

/// Answers framed requests until the input closes or nothing arrives for `idle` seconds.
///
/// Replies: `P` when ready, `T size` and the text for each piece, then `F reason inputs reused prefill tokens seconds
/// proposed accepted`, or `E overflow`. SIGUSR1 stops the current answer.
fn serve(engine: &mut Engine, mut helper: Option<&mut Engine>, idle: i32) {
    unsafe { watch_cancel() };
    println!("P");
    let mut input = BufReader::new(io::stdin());
    let mut header = String::new();
    // o que o BufReader já leu não aparece mais para o poll
    while !input.buffer().is_empty() || unsafe { wait_input(idle) } {
        header.clear();
        if input.read_line(&mut header).unwrap() == 0 {
            return;
        }
        unsafe { reset_cancel() };
        let request = Request::read(&header, &mut input).expect("Invalid request");
        let result = engine.generate(&request, helper.as_deref_mut(), &mut |text| {
            if !text.is_empty() {
                let mut out = io::stdout().lock();
                writeln!(out, "T {}", text.len()).unwrap();
                out.write_all(text).unwrap();
                out.flush().unwrap();
            }
        });
        match result {
            Ok(s) => println!(
                "F {} {} {} {} {} {} {} {}",
                s.reason,
                s.inputs,
                s.reused,
                s.prefill,
                engine.cache.last().map_or(0, |c| c.continuation.len()),
                s.seconds,
                s.helper_proposed,
                s.helper_accepted
            ),
            Err(Stop::Overflow) => println!("E overflow"),
            Err(Stop::Cancelled) => println!("F cancel 0 0 0 0 0 0 0"),
        }
    }
}

fn main() {
    let mut args = std::env::args().skip(1).peekable();
    let path = args.next().expect(
        "Usage: matuta GGUF [max_tokens] [--framed] [--plain] [--serve SECONDS] [--draft GGUF | --mtp GGUF], one request per line",
    );
    let limit = args
        .next_if(|v| !v.starts_with("--"))
        .map_or(128, |v| v.parse().unwrap());
    assert!((1..8192).contains(&limit));
    let mut framed = false;
    let mut plain = false;
    let mut kv_mode = KvMode::Auto;
    let mut draft_path = None;
    let mut mtp_path = None;
    let mut idle = None;
    while let Some(arg) = args.next() {
        match arg.as_str() {
            "--framed" => framed = true,
            "--plain" => plain = true,
            "--kv-q8" => kv_mode = KvMode::Q8,
            "--kv-f16" => kv_mode = KvMode::F16,
            "--serve" => idle = Some(args.next().expect("Missing seconds").parse().unwrap()),
            "--mtp" => mtp_path = Some(args.next().expect("Missing MTP GGUF")),
            "--draft" => draft_path = Some(args.next().expect("Missing draft GGUF")),
            _ => panic!("Unknown option {arg}"),
        }
    }
    assert!(
        unsafe { same_library() },
        "llama.cpp changed since the build. Run build.sh again"
    );
    unsafe {
        llama_backend_init();
    }
    let _backend = Backend;
    let mut engine = Engine::load(
        CString::new(path).unwrap(),
        if draft_path.is_some() { MAX_COPY } else { 0 },
        false,
        kv_mode,
    );
    assert!(draft_path.is_none() || mtp_path.is_none(), "Choose one draft method");
    if let Some(path) = mtp_path {
        engine.mtp = Some(Box::new(Engine::load(CString::new(path).unwrap(), 0, false, KvMode::F16)));
    }
    let mut helper = draft_path.map(|path| Engine::load(CString::new(path).unwrap(), 0, true, kv_mode));
    if let Some(small) = &helper {
        assert!(
            unsafe { compatible_tokens(engine.model, small.model) },
            "Draft vocabulary mismatch"
        );
    }
    if let Some(idle) = idle {
        return serve(&mut engine, helper.as_mut(), idle);
    }
    for line in io::stdin().lock().lines() {
        let request = Request {
            limit,
            context: 8192,
            stable: chat_prompt(&line.unwrap(), plain),
            ..Request::default()
        };
        let mut output = Vec::new();
        let s = engine
            .generate(&request, helper.as_mut(), &mut |text| {
                output.extend_from_slice(text)
            })
            .expect("Context overflow");
        let generated = engine.cache.last().unwrap().continuation.len();
        if framed {
            println!(
                "{} {generated} {} {} {} {} {} {} {}",
                s.inputs,
                s.seconds,
                output.len(),
                s.reused,
                s.proposed,
                s.accepted,
                s.helper_proposed,
                s.helper_accepted
            );
        }
        let mut stdout = io::stdout().lock();
        stdout.write_all(&output).unwrap();
        if !framed {
            writeln!(stdout).unwrap();
        }
        stdout.flush().unwrap();
    }
}

#[test]
fn draft_checks_the_generated_prefix() {
    assert_eq!(draft(&[1, 2], &[1, 2, 3, 4], &[1, 2], 6), &[3, 4]);
    assert!(draft(&[1, 3], &[1, 2, 3, 4], &[1, 3], 6).is_empty());
    assert!(draft(&[1, 2], &[1, 2], &[1, 2], 6).is_empty());
}

#[test]
fn draft_uses_a_matching_suffix() {
    let tokens = [1, 2, 3, 4, 5, 6, 7, 8, 1, 2, 3, 4, 5, 6];
    assert_eq!(draft(&tokens, &[], &tokens, 6)[..2], [7, 8]);
    assert!(draft(&tokens, &[], &tokens, 7).is_empty());
    assert!(draft(&tokens[..8], &[], &tokens[..8], 6).is_empty());
}

#[test]
fn copy_budget_asks_for_longer_matches_after_mistakes() {
    let mut budget = CopyBudget::default();
    assert_eq!(budget.suffix, 6);
    budget.record(15, 2);
    assert_eq!(budget.suffix, 12);
    budget.record(15, 9);
    assert_eq!(budget.suffix, 12);
    for _ in 0..5 {
        budget.record(15, 0);
    }
    assert_eq!(budget.suffix, 48);
    for _ in 0..5 {
        budget.record(15, 15);
    }
    assert_eq!(budget.suffix, 6);
}

#[test]
fn draft_budget_follows_recent_acceptance() {
    let mut budget = DraftBudget::default();
    assert_eq!(budget.width(1), 3);
    budget.record(3, 3);
    assert_eq!(budget.width(4), MAX_DRAFT as usize);
    budget.record(5, 1);
    assert_eq!(budget.width(6), 2);
}

#[test]
fn draft_budget_pauses_and_retries() {
    let mut budget = DraftBudget::default();
    budget.record(3, 0);
    assert_eq!(budget.width(10), 0);
    assert_eq!(budget.width(17), 0);
    assert_eq!(budget.width(18), 3);
}

#[test]
fn context_grows_to_fit_prompt_and_output() {
    for (required, capacity) in [
        (1, 512),
        (512, 512),
        (513, 1024),
        (2049, 2560),
        (3585, 4096),
        (4097, 8192),
        (8192, 8192),
    ] {
        assert_eq!(context_capacity(required), capacity);
    }
}

#[test]
fn plain_prompt_has_no_system_message() {
    let plain = chat_prompt("oi", true);
    assert!(plain.starts_with("<|turn>user\noi<turn|>\n"));
    let full = chat_prompt("oi", false);
    assert!(full.starts_with("<|turn>system\n") && full.ends_with(&plain));
}

#[test]
fn request_reads_header_and_texts() {
    let header = "2048 8192 0.2 20 0.95 0 1 42 5 2 0\n";
    let request = Request::read(header, &mut "olá\nab".as_bytes()).unwrap();
    assert_eq!(
        (request.limit, request.context, request.seed),
        (2048, 8192, 42)
    );
    assert_eq!(
        (request.stable.as_str(), request.tail.as_str()),
        ("olá\n", "ab")
    );
    assert!(request.grammar.is_empty());
}

#[test]
fn request_rejects_bad_input() {
    assert_eq!(Request::read("1 2 3\n", &mut io::empty()), None);
    assert_eq!(
        Request::read("1 2 0 1 1 0 0 1 9 0 0\n", &mut "abc".as_bytes()),
        None
    );
}

#[test]
fn shared_prefix_stops_at_first_user_turn() {
    assert_eq!(shared_prefix_length(&[2, 7, 8, 4, 7, 8], &[7, 8]), 3);
    assert_eq!(shared_prefix_length(&[1; 150], &[2]), 128);
    assert_eq!(shared_prefix_length(&[1; 4], &[]), 4);
    assert_eq!(shared_prefix_length(&[], &[2]), 0);
    let mut tokens = vec![1; 580];
    tokens.push(2);
    assert_eq!(shared_prefix_length(&tokens, &[2]), 512);
}

#[test]
fn common_prefix_counts_matching_tokens() {
    assert_eq!(common_prefix_len(&[1, 2, 3, 4], &[1, 2, 5]), 2);
    assert_eq!(common_prefix_len(&[1, 2], &[1, 2, 3]), 2);
    assert_eq!(common_prefix_len(&[], &[1, 2]), 0);
}

#[test]
fn thought_guard_caps_budget_and_catches_repetition_loops() {
    assert_eq!(thought_limit(2048), 1536);
    assert_eq!(thought_limit(4096), 2048);
    assert_eq!(thought_limit(900), 600);
    let mut looped = vec![1, 2, 3];
    let block: Vec<i32> = (10..20).collect();
    looped.extend_from_slice(&block);
    looped.extend_from_slice(&block);
    assert!(!has_thought_loop(&looped));
    looped.extend_from_slice(&block);
    assert!(has_thought_loop(&looped));
    assert!(opens_thought("<|turn>model\n<|channel>thought\nVou pensar.\n"));
    assert!(!opens_thought("<|turn>model\n<|channel>thought\n<channel|>"));
    assert!(!KvMode::Auto.uses_q8(4096));
    assert!(KvMode::Auto.uses_q8(8192));
    assert!(KvMode::Q8.uses_q8(512));
    assert!(!KvMode::F16.uses_q8(8192));
    assert!(can_trim_live_swa(900, 259));
    assert!(can_trim_live_swa(1500, 1450));
    assert!(!can_trim_live_swa(1500, 259));
}
