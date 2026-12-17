# Design and verification notes

## Ingestion

The [Help Center API](https://developer.zendesk.com/api-reference/help_center/help-center-api/articles/) provides public article bodies, stable IDs and canonical URLs. A browser scraper would also download page navigation and add a browser dependency. The job checks the total across pages before syncing. A mismatch fails the run so another crawl can get a consistent snapshot.

Ten English sections cover setup, media, playlists and scheduling. Section membership picks up new articles without a changing top-30 cutoff. The single-video YouTube guide is required explicitly because the dashboard, live and playlist apps answer different questions. A reduced corpus lowers indexing work but cannot answer every support question. Markdown keeps relative links, lists, headings, code and useful image descriptions. Screenshots without useful alt text lose visual detail.

## Retrieval

The [Assistants API was retired](https://developers.openai.com/api/docs/assistants/migration). The Chat Playground and [Responses File Search](https://developers.openai.com/api/docs/guides/tools-file-search) share a vector store, prompt and model. The user question stays separate from the verbatim instructions. The CLI requires retrieval and requests up to eight results. Playground can choose its own queries and result count. The live test verifies that cited URLs occurred in retrieved text. It cannot establish the truth of every generated sentence.

Each full Markdown article stays on disk. Its smaller upload files repeat the title and canonical source so a match near the end can still cite the guide. Splitting prefers paragraphs, lines and spaces, then UTF-8 boundaries. Large code blocks or tables can span files. No body overlap keeps repeated text and embedding volume down. The byte budget avoids a tokenizer dependency at the cost of smaller chunks for non-ASCII text. Each nonempty part fits inside one static 4096-token window. Chunk counts are derived from completed parts because the indexing response reports file status.

## Recovery and hosting

SHA-256 covers the exact ordered payloads. File attributes persist on OpenAI, so disposable runners need no AWS credentials, persistent volume or cache. Reading all managed file metadata costs a paginated scan per run. This is practical at the current scale. Use a dedicated store. A replacement uploads all parts for the changed article and removes the old managed files only after indexing succeeds. A retry reuses completed parts. Brief overlap between versions is possible. The job deliberately retains missing articles since disappearance from one snapshot may be temporary. Review withdrawn articles separately.

GitHub Actions runs the same Docker image recipe as local development and gives reviewers a run summary and downloadable JSON. The daily and manual triggers share one concurrency group. Avoid simultaneous local writes to the same store. Schedules can be delayed and [GitHub can disable idle public workflows after 60 days](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/disable-and-enable-workflows). To stop daily sync, disable the workflow. Existing OpenAI files and vector storage persist until removed.

## Checks against the live service

The trial bot's answer described Files/Assets, Apps, YouTube, a video URL, optional playback controls and Save. The [source guide](https://support.optisigns.com/hc/en-us/articles/360051014713-How-to-Use-YouTube-with-OptiSigns) and [Playground capture](playground.png) cover the same path. The first model tried gave six steps. GPT-5.4 mini with low verbosity kept the captured answer within five bullets.

The initial crawl found 399 public English articles. Four guides indexed locally before the [first cloud run](https://github.com/KwanFam26022005/Fullstack-Take-Home-Test/actions/runs/50083506025) added 64 and skipped those four. The store reported 112 completed files for 68 distinct articles. A [repeat run](https://github.com/KwanFam26022005/Fullstack-Take-Home-Test/actions/runs/50084791328) skipped all 68 and uploaded zero files. Tests simulate changed content, failed replacement and partial recovery without editing public guides.
