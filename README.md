# AI Voice Support

## Phase 1

`main.py` runs the original five-second microphone -> Faster Whisper -> Gemini LLM -> Gemini TTS -> speaker pipeline. Copy `.env.example` to `.env`, add a Gemini API key, and run `.\.python\python.exe main.py`.

## Phase 2: continuous voice agent

The LiveKit agent uses room audio and LiveKit's own turn handling for the WebRTC session. It uses Gemini speech recognition, Gemini streaming LLM, local quantized Kokoro TTS, and Silero VAD. `voice_agent/vad.py` supplies the local Silero model path to the LiveKit plugin. It keeps the last 12 chat items in each room session. Speaking while it responds interrupts playback. Providers are constructed separately in `build_providers` in `voice_agent/livekit_agent.py` and can be swapped for other LiveKit-compatible adapters.

The earlier standalone capture and turn-processing experiments have been removed. The Phase 1 baseline and the existing `.tools/livekit/probe.py` audio smoke test are retained. Run that smoke test with `.\.python\python.exe .tools/livekit/probe.py` while the LiveKit server and Python agent are running; it publishes generated speech and reports transcripts and returned audio. Browser testing is still needed to judge microphone quality and audible interruption behavior.

## Run locally

Install dependencies with `.\.python\python.exe -m pip install -r requirements.txt`. Add `GEMINI_API_KEY` to `.env`. Set `GEMINI_STT_MODEL` to choose a separate transcription model. Place the [Kokoro ONNX release model files](https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.1) at `.models/kokoro/kokoro-v1.0.int8.onnx` and `.models/kokoro/voices-v1.0.bin`.

Start the official LiveKit server in one PowerShell terminal:

```powershell
.\.tools\livekit\livekit-server.exe --dev
```

In a second terminal, start the agent:

```powershell
.\.python\python.exe -m voice_agent.livekit_agent dev
```

In a third terminal, create a room and serve the minimal browser client:

```powershell
.\.python\python.exe setup_room.py
.\.python\python.exe -m http.server 8000 --directory browser_test
```

Open `http://127.0.0.1:8000`, paste the printed token, and connect. The browser publishes microphone audio and plays the agent's response. The first agent join can take a few seconds while local models load.

The server's `devkey` / `secret` credentials and printed browser token are for local testing only. Gemini API usage is subject to Google free-tier quotas. Transcription runs after each speech turn and does not produce partial words while you speak. The active voice pipeline does not yet use RAG or business tools. Step 3's local knowledge index is tested separately below.

## Manual Phase 2 check

Use headphones to prevent the speaker from feeding back into the microphone. Keep the server, agent, and browser server terminals open. In the browser, click **Connect and publish microphone** once and allow microphone access.

1. Confirm the page says **microphone published** and **Other participants: 1**. The agent terminal should say `registered worker` and then `received job request`.
2. Ask, “What can you help me with?” The transcript list should show your words, followed by the agent's reply. **Agent audio: subscribed** should appear and you should hear the reply.
3. Ask a second question without clicking Connect again. This checks continuous capture and repeated turns.
4. Say, “I have a question about an order,” pause briefly in the middle, then finish. Check that the transcript remains one sensible utterance. After a longer pause, the agent should respond.
5. While the agent is speaking, start another question. Its speech should stop and it should answer the new question. Try speaking clearly for more than a quarter second.
6. Ask, “My name is Sam.” Then ask, “What name did I just tell you?” The agent should answer Sam within the same room session. Disconnecting starts a new session.

If **Other participants** stays at 0, check the server and agent terminals. If the transcript never shows your words, check browser microphone permission and Gemini errors in the agent terminal. If the transcript appears but you hear no reply, click **Enable agent audio** if it appears, then check device volume and Kokoro errors. The agent's first response can be slower while local speech components initialize. Performance measurement was deliberately left out of this phase.

## Phase 3, Step 2: NovaTech knowledge base

NovaTech Electronics is a fictional consumer electronics retailer created for this learning project. Its products, prices, contacts, and policies are original demo content and are not real offers. The `.example` email and website addresses are deliberately non-operational. NovaTech has no affiliation with OnePlus.

The knowledge base uses five static Markdown files:

| File | Purpose |
| --- | --- |
| [company_info.md](knowledge_base/company_info.md) | Business scope, demo contact details, support hours, and the limits of a static support agent. |
| [product_catalog.md](knowledge_base/product_catalog.md) | Seven fictional products with prices and a small set of specifications. |
| [warranty_policy.md](knowledge_base/warranty_policy.md) | The 12-month warranty, exclusions, and repair process. |
| [returns_and_refunds.md](knowledge_base/returns_and_refunds.md) | The 7-day return window, inspection, remedies, and refund stages. |
| [shipping_and_orders.md](knowledge_base/shipping_and_orders.md) | Shipping charges, delivery estimates, and cancellation before dispatch. |

Each document uses topic headings so a later ingestion script can split related facts into useful chunks. The future flow is STT -> retrieve document sections -> Gemini response with conversation history -> Kokoro speech. At this step the documents are **not yet connected to the voice agent**; spoken answers should not be treated as knowledge-base validation yet. No new dependencies are needed to read or maintain these files.

### Reference attribution

Reference pages were checked on 2026-12-23:

- [OnePlus India warranty policy](https://www.oneplus.in/support/warranty-policy): accessible; reference for the general topics of defect coverage, exclusions, and claim evidence.
- [OnePlus India terms of sales](https://www.oneplus.in/legal/terms-of-sales): accessible; reference for separating cancellation, warranty, and delivery topics. The page labels its own last update as July 2023.
- [OnePlus India shopping help](https://www.oneplus.in/support/shopping-help/details): inaccessible through the browsing tool during this review; its contents were not used.

These pages were background references, not a source of NovaTech's commercial promises. NovaTech's policy periods, refund stages, prices, and products are fictional choices. In particular, do not attribute the demo's 7-day return window or dispatch-based cancellation rule to OnePlus. No scraper, copied policy text, or automated ingestion service was added.

### Check the documents independently

Open the relevant Markdown file and locate the answer under its topic heading. These expected answers also provide simple test cases for the later retrieval step:

| Question | Expected answer | Document |
| --- | --- | --- |
| What products do you sell? | Two phones, one tablet, earbuds, a watch, an adapter, and a cable. | Product catalog |
| What is the warranty? | 12 months from delivery for manufacturing defects, for all seven catalog products. | Warranty |
| Can I return a product after ten days? | Outside the 7-day standard return window; an eligible defect may still qualify for warranty service. | Returns; warranty |
| How long does a return refund take? | Up to 3 business days for inspection after receipt, then up to 2 to initiate an approved refund, then another 5 to 7 for payment-provider credit. Pickup and transit are additional. | Returns |
| Is a screen cracked by dropping the phone covered? | No; accidental damage is excluded. A paid estimate would require inspection. | Warranty |
| Can I cancel after shipping? | No. An eligible return can be requested after delivery. | Shipping |
| What does shipping cost for the INR 599 cable? | INR 99. Free shipping starts at an INR 1,999 product subtotal. | Shipping |
| What is my order's current location? | Not available in this static knowledge base; do not invent tracking details. | Company information; shipping |

For later follow-up testing, ask about Nova One Pro, then ask, "How much storage does it have?" The catalog answer is 256 GB. Retrieving that answer using conversation history will be implemented and tested during RAG integration. Memory and barge-in can still be tested using the existing Phase 2 browser procedure above.

## Phase 3, Step 3: local semantic retrieval

This step searches the documents independently. The voice agent still uses the Phase 2 pipeline; connecting retrieved facts to Gemini is Step 4.

### How it works

1. `rag/embeddings.py` loads `sentence-transformers/all-MiniLM-L6-v2` on the CPU. It turns text into normalized 384-number vectors. Similar meanings tend to produce nearby vectors. The model is cached once per process, with downloaded files under `.models/embeddings/`.
2. `rag/ingestion.py` reads the five Markdown documents and splits them by heading. Each chunk includes its document title and section heading. Long sections split at paragraph or sentence boundaries, with whitespace splitting only as a fallback. Actual tokenizer counts, including headings and special tokens, keep chunks within the model's input limit.
3. Ingestion embeds the chunks in batches of eight and stores vectors alongside `text`, `source`, `section`, and `embedding_model` in Qdrant. Qdrant runs inside Python and persists to `data/qdrant/`; no Docker, paid API, or database server is needed.
4. `rag/retrieval.py` embeds only the question and finds the three closest stored vectors using cosine similarity. Results include the original text and its source. Keep a `Retriever` instance open for repeated queries; the model and client are reused.

Dependencies added: `sentence-transformers==6.3.0` and `qdrant-client==1.21.0`. Sentence Transformers brings PyTorch and Transformers; CPU execution and the small MiniLM model are used for this laptop. The first model download needs internet; cached inference and embedded storage run locally. No new API key is needed.

References: [MiniLM model card](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2), [Qdrant Python local-mode documentation](https://github.com/qdrant/qdrant-client#local-mode).

### Run and test independently (PowerShell)

No LiveKit server, browser, Gemini request, or microphone is required for these checks.

```powershell
cd D:\ai-voice-support
.\.python\python.exe -m pip install -r requirements.txt
.\.python\python.exe -m rag.ingestion
.\.python\python.exe -m rag.retrieval "How much storage does the Nova One Pro have?"
.\.python\python.exe -m rag.retrieval "Can I return a product after ten days?"
.\.python\python.exe -m rag.retrieval "Is a screen cracked by dropping the phone covered?"
.\.python\python.exe -m rag.retrieval "Can I cancel after shipping?"
```

Inspect the returned sections for 256 GB, the 7-day return window, accidental-damage exclusions, and cancellation only before dispatch, respectively. These commands print evidence passages, not generated answers.

Run ingestion again: the chunk count should stay the same for unchanged documents. Run retrieval in another command afterward: it should reuse the saved index. After editing or deleting a Markdown document, rerun ingestion to rebuild the collection. Ingestion reads and embeds first, then replaces the collection; an interruption during replacement can require rerunning ingestion. Do not run ingestion on every query.

Embedded Qdrant allows only one process to open this storage directory at a time. Close any running retrieval process before rebuilding. If the index is missing, run ingestion first. The generated index and model downloads are ignored by Git.

To explicitly test offline operation after the first successful model download, set `$env:HF_HUB_OFFLINE='1'` in the PowerShell terminal and rerun retrieval. A message about using the cached commit is expected. Restore normal download behavior with `Remove-Item Env:HF_HUB_OFFLINE` when needed.

Verification on 2026-12-23: ingestion produced 28 chunks (maximum 237 tokens against the 256-token limit). Re-ingestion preserved the same 28 IDs. Independent retrieval found the expected evidence within the top three results for product storage, day-10 returns, accidental screen damage, shipped-order cancellation, refund timing, cable shipping charges, and warranty duration. Cached offline retrieval, invalid-input handling, missing-index guidance, and model reuse passed. `pip check` and Phase 1/2 imports passed. The voice source files were unchanged; a live microphone conversation was not repeated for this isolated retrieval step.

### What this test does not establish

Similarity scores are rankings, not probabilities that an answer is correct. Search can return loosely related passages for an unknown question. A broad question can need more context than three chunks, and a follow-up such as "How much storage does it have?" does not identify a product on its own. Conversation-aware retrieval and grounded answers with appropriate abstention belong to Step 4. This step does not change VAD, endpointing, memory, interruption handling, or audio playback.
