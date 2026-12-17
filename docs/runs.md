# Daily sync verification

The [workflow](https://github.com/KwanFam26022005/Fullstack-Take-Home-Test/actions/workflows/daily.yml) runs on a GitHub-hosted Linux runner at 22:17 UTC. These verification runs were triggered manually through the same workflow. [Download the last verified summary](last-run.json) or open a run below for the original counters.

| Run on 17 Dec 2026 (UTC) | Added | Updated | Skipped | Indexed files | Failed |
|---|---:|---:|---:|---:|---:|
| [Initial cloud sync](https://github.com/KwanFam26022005/Fullstack-Take-Home-Test/actions/runs/50083506025) | 64 | 0 | 4 | 100 | 0 |
| [Unchanged input](https://github.com/KwanFam26022005/Fullstack-Take-Home-Test/actions/runs/50085092473) | 0 | 0 | 68 | 0 | 0 |
| [Preserve section links](https://github.com/KwanFam26022005/Fullstack-Take-Home-Test/actions/runs/50089951538) | 0 | 21 | 47 | 62 | 0 |
| [Clean up old references](https://github.com/KwanFam26022005/Fullstack-Take-Home-Test/actions/runs/50090862199) | 0 | 0 | 68 | 0 | 0 |
| [Final repeat](https://github.com/KwanFam26022005/Fullstack-Take-Home-Test/actions/runs/50091096430) | 0 | 0 | 68 | 0 | 0 |

Four guides already existed from the local run. The first cloud run brought the total to 68 guides and 112 files. A subsequent conversion change preserved the destinations of 136 table-of-contents links in 21 guides. It replaced 59 old parts with 62 new ones. The source articles themselves did not need to change.

The Files API initially removed the old uploads while the store still listed their references. The cleanup run explicitly detached 59 references. A separate check matched all 115 completed parts by article ID, SHA-256 and part number against the generated Markdown. The final repeat performed no uploads or removals.

Each indexed file carries one bounded chunk. Counts in the table show successful new indexing operations in each run. The store total includes earlier runs.
