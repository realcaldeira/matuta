#include <llama.h>
#include <string.h>
#include <math.h>
#include <poll.h>
#include <errno.h>
#include <signal.h>
#include <pthread/qos.h>

static volatile sig_atomic_t cancel_requested;

static void on_cancel(int number) { cancel_requested = number; }
void watch_cancel(void) { signal(SIGUSR1, on_cancel); }
void reset_cancel(void) { cancel_requested = 0; }
bool cancelled(void) { return cancel_requested; }

/* False when nothing arrives in time. A closed input counts as arrival. */
bool wait_input(int seconds) {
    struct pollfd input = {.fd = 0, .events = POLLIN};
    int ready;
    do ready = poll(&input, 1, seconds * 1000);
    while (ready < 0 && errno == EINTR); /* um cancelamento com o motor parado não é entrada */
    return ready != 0;
}

/* Structs are passed by value, so another llama.cpp version could read them wrong. */
bool same_library(void) { return !strcmp(llama_version(), LLAMA_BUILT); }

struct llama_sampler *open_sampler(const struct llama_model *model, float temperature, int top_k, float top_p,
                                   float min_p, float presence, uint32_t seed) {
    struct llama_sampler *chain = llama_sampler_chain_init(llama_sampler_chain_default_params());
    if (presence != 0) {
        int size = llama_vocab_n_tokens(llama_model_get_vocab(model));
        llama_sampler_chain_add(chain, llama_sampler_init_penalties(size, 64, 1, 0, presence));
    }
    if (temperature <= 0) {
        llama_sampler_chain_add(chain, llama_sampler_init_greedy());
        return chain;
    }
    llama_sampler_chain_add(chain, llama_sampler_init_top_k(top_k));
    llama_sampler_chain_add(chain, llama_sampler_init_top_p(top_p, 1));
    if (min_p > 0) llama_sampler_chain_add(chain, llama_sampler_init_min_p(min_p, 1));
    llama_sampler_chain_add(chain, llama_sampler_init_temp(temperature));
    llama_sampler_chain_add(chain, llama_sampler_init_dist(seed));
    return chain;
}

struct llama_sampler *open_grammar(const struct llama_model *model, const char *rules) {
    return llama_sampler_init_grammar(llama_model_get_vocab(model), rules, "root");
}

static llama_token_data_array read_logits(struct llama_context *ctx, int row, llama_token_data *candidates) {
    const float *logits = llama_get_logits_ith(ctx, row);
    int size = llama_vocab_n_tokens(llama_model_get_vocab(llama_get_model(ctx)));
    for (int i = 0; i < size; i++) candidates[i] = (llama_token_data){i, logits[i], 0};
    return (llama_token_data_array){candidates, size, -1, false};
}

static llama_token_data_array read_logits_fast(struct llama_context *ctx, int row, llama_token_data *candidates, float margin) {
    if (margin <= 0) return read_logits(ctx, row, candidates);
    const float *logits = llama_get_logits_ith(ctx, row);
    int size = llama_vocab_n_tokens(llama_model_get_vocab(llama_get_model(ctx)));
    float max_v = -INFINITY;
    for (int i = 0; i < size; i++) {
        if (logits[i] > max_v) max_v = logits[i];
    }
    if (!isfinite(max_v)) return read_logits(ctx, row, candidates);
    float cutoff = max_v - margin;
    int kept = 0;
    for (int i = 0; i < size; i++) {
        if (logits[i] >= cutoff) candidates[kept++] = (llama_token_data){i, logits[i], 0};
    }
    if (kept == 0) return read_logits(ctx, row, candidates);
    return (llama_token_data_array){candidates, kept, -1, false};
}

llama_token pick_token(struct llama_context *ctx, int row, struct llama_sampler *chain,
                       struct llama_sampler *grammar, llama_token_data *candidates, float margin) {
    llama_token_data_array all = read_logits_fast(ctx, row, candidates, margin);
    llama_sampler_apply(chain, &all);
    llama_token token = all.data[all.selected].id;
    if (grammar) { /* Checking one token is cheap. The whole vocabulary only when that one is not allowed. */
        llama_token_data one = {token, 1, 0};
        llama_token_data_array single = {&one, 1, -1, false};
        llama_sampler_apply(grammar, &single);
        if (one.logit == -INFINITY) {
            all = read_logits(ctx, row, candidates);
            llama_sampler_apply(grammar, &all);
            llama_sampler_apply(chain, &all);
            token = all.data[all.selected].id;
        }
        llama_sampler_accept(grammar, token);
    }
    llama_sampler_accept(chain, token);
    return token;
}

unsigned int begin_draft(void) {
    qos_class_t previous = qos_class_self();
    if (previous == QOS_CLASS_UNSPECIFIED) return 0;
    if (pthread_set_qos_class_self_np(QOS_CLASS_BACKGROUND, 0)) return 0;
    return previous;
}

void end_draft(unsigned int previous) {
    if (previous) pthread_set_qos_class_self_np(previous, 0);
}

struct llama_model *open_weights(const char *path) {
    if (!llama_supports_gpu_offload()) return NULL;
    struct llama_model_params params = llama_model_default_params();
    params.n_gpu_layers = -1;
    params.load_mode = LLAMA_LOAD_MODE_MMAP;
    params.lazy_mode = LLAMA_LAZY_MODE_ON;
    return llama_model_load_from_file(path, params);
}

struct llama_context *open_context(struct llama_model *model, uint32_t rollback, bool helper, uint32_t capacity, uint32_t batch, bool kv_q8) {
    struct llama_context_params params = llama_context_default_params();
    params.n_ctx = capacity;
    params.n_rs_seq = rollback;
    if (helper) {
        params.n_seq_max = 2;
        params.kv_unified = true;
    }
    params.n_batch = batch;
    params.n_ubatch = capacity <= 4096 && batch > 128 ? 128 : batch;
    params.flash_attn_type = LLAMA_FLASH_ATTN_TYPE_ENABLED;
    params.swa_full = false; /* O Gemma só olha os últimos 1024 tokens na maioria das camadas. A sobra de n_ubatch cobre os palpites desfeitos. */
    if (kv_q8) {
        params.type_k = GGML_TYPE_Q8_0;
        params.type_v = GGML_TYPE_Q8_0;
    }
    params.n_threads = 1;
    params.n_threads_batch = 1;
    return llama_init_from_model(model, params);
}

int process_tokens(struct llama_context *ctx, struct llama_batch_ext *batch,
                   const llama_token *tokens, int count, int pos, bool verify, bool last) {
    llama_batch_ext_clear(batch);
    for (int i = 0; i < count; i++) {
        llama_pos position = pos + i;
        int index = llama_batch_ext_add_token(batch, 0, tokens[i]);
        if (index < 0 || !llama_batch_ext_set_pos(batch, index, &position) ||
            !llama_batch_ext_set_output_logits(batch, index, verify || (last && i == count - 1))) return -1;
    }
    return llama_process(ctx, LLAMA_PROCESS_TYPE_DECODE, batch);
}

bool compatible_tokens(const struct llama_model *target, const struct llama_model *draft) {
    const struct llama_vocab *a = llama_model_get_vocab(target);
    const struct llama_vocab *b = llama_model_get_vocab(draft);
    if (llama_vocab_n_tokens(a) != llama_vocab_n_tokens(b)) return false;
    for (int i = 0; i < llama_vocab_n_tokens(a); i++) {
        if (strcmp(llama_vocab_get_text(a, i), llama_vocab_get_text(b, i)) ||
            llama_vocab_is_eog(a, i) != llama_vocab_is_eog(b, i)) return false;
    }
    return true;
}

struct llama_context *open_mtp_context(struct llama_model *model, struct llama_context *target) {
    const struct llama_model *base = llama_get_model(target);
    if (llama_model_n_embd_out(model) != llama_model_n_embd_out(base) ||
        llama_vocab_n_tokens(llama_model_get_vocab(model)) != llama_vocab_n_tokens(llama_model_get_vocab(base))) return NULL;
    struct llama_context_params params = llama_context_default_params();
    params.ctx_type = LLAMA_CONTEXT_TYPE_MTP;
    params.ctx_other = target;
    params.n_ctx = llama_n_ctx(target);
    params.n_batch = 32;
    params.n_ubatch = 32;
    params.n_threads = 1;
    params.n_threads_batch = 1;
    params.flash_attn_type = LLAMA_FLASH_ATTN_TYPE_ENABLED;
    params.swa_full = false;
    struct llama_context *draft = llama_init_from_model(model, params);
    if (draft) {
        llama_set_embeddings_nextn(target, true, true);
        llama_set_embeddings_nextn(draft, true, true);
    }
    return draft;
}

int mtp_step(struct llama_context *draft, struct llama_batch_ext *batch,
             struct llama_context *source, int row, llama_token token, llama_pos position) {
    const float *state = llama_get_embeddings_nextn_ith(source, row);
    if (!state) return -1;
    struct llama_embd embedding = {state, 1, (size_t)llama_model_n_embd_out(llama_get_model(source))};
    llama_batch_ext_clear(batch);
    int index = llama_batch_ext_add_token(batch, 0, token);
    if (index < 0 || !llama_batch_ext_set_pos(batch, index, &position) ||
        !llama_batch_ext_set_embd_state(batch, index, embedding) ||
        !llama_batch_ext_set_output_logits(batch, index, true)) return -1;
    return llama_process(draft, LLAMA_PROCESS_TYPE_DECODE, batch);
}
