# AlgoMind AI

An interactive platform for learning algorithms: step through them, ask an AI
tutor about what you see, and test yourself.

## Problem statement

Students often read BFS, dynamic programming or tree code without seeing how
the data changes as it runs. General chatbots can explain an algorithm, but
they do not know which input you are using or which step you are on. AlgoMind AI
runs the algorithm in Python, shows every intermediate state, and gives that
same state to the language model when you ask a question.

## Features

| Area | What it does |
| --- | --- |
| BFS visualizer | Build or type a graph, choose start and destination, watch the queue, visited set, traversal order and shortest path |
| Fibonacci visualizer | Bottom-up DP table with the two cells being read and the one being written, plus recursion vs memoization vs tabulation |
| BST visualizer | Insert, search, inorder, preorder and postorder with animated playback |
| Playback | Play, pause, previous, next, reset, scrubber and speed, with the matching code line highlighted |
| AI tutor | Chat that receives the real execution data for the current step; history is saved and can be cleared |
| AI quiz | 5 or 10 multiple-choice questions by topic and difficulty, validated before use and scored on the server |
| Built-in quiz | Used when AI is unavailable and labelled as such |
| Progress | Visualizers opened, runs completed, quiz accuracy, recent activity and rule-based recommendations |

## Technology stack

Python 3.12+, Flask, Flask-SQLAlchemy, SQLite, HTML, CSS, vanilla JavaScript,
SVG, pytest. Gemini or Ollama are called over HTTP with `requests`; no AI SDK,
frontend framework or visualization library is used.

## Architecture

```
Browser (templates + JS)
   |  JSON over REST, with a CSRF token
Flask routes            validate the request, shape the response
   |
Services                execution, tutor, quiz, progress, AI
   |            \              \
Algorithms       SQLite         Gemini or Ollama
(pure Python)
```

Two design decisions are worth explaining:

1. **Snapshots.** Each algorithm runs once in Python and records a list of
   states. The browser only replays that list, so no algorithm logic is
   duplicated in JavaScript.
2. **The server rebuilds the tutor's context.** The browser sends the input and
   a step number. The server runs the engine again and puts that result in the
   prompt, so the model is not given execution data made up by the client.

## Folder structure

```
algomind/
  app.py                 application factory, CSRF, error handling
  config.py              settings from environment variables
  algorithms/            bfs.py, fibonacci.py, bst.py
  services/              execution, ai_service, tutor_service, quiz_service,
                         question_bank, progress_service, topics, validation
  database/              db.py, models.py
  routes/                main, algorithm, ai, quiz, progress
  templates/             one page per feature, plus shared macros
  static/                css, js, images
  tests/                 pytest suite
  docs/screenshots/
```

## Installation

Windows (PowerShell):

```powershell
cd algomind
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

If PowerShell blocks activation, run
`Set-ExecutionPolicy -Scope Process RemoteSigned` first.

macOS or Linux:

```bash
cd algomind
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

## Environment variables

| Variable | Default | Purpose |
| --- | --- | --- |
| `AI_PROVIDER` | `gemini` | `gemini`, `ollama` or `none` |
| `GEMINI_API_KEY` | empty | Key from <https://aistudio.google.com/apikey> |
| `GEMINI_MODEL` | `gemini-3.8-flash` | Change this if Google retires the model |
| `OLLAMA_URL` | `http://localhost:11434` | Local Ollama server |
| `OLLAMA_MODEL` | `llama3.2` | Run `ollama pull llama3.2` first |
| `SECRET_KEY` | generated | Signs the session cookie |
| `SESSION_COOKIE_SECURE` | `0` | Set to `1` behind HTTPS |
| `DATABASE_URL` | `instance/algomind.db` | Optional SQLAlchemy URL |

Restart the app after editing `.env`. Free-tier limits and model names change,
so check Google's current documentation if a request fails.

## Running the application

```bash
python app.py
```

Open <http://127.0.0.1:5000>. The database is created on first start. This is
Flask's development server; use a production server such as Waitress or
Gunicorn if you deploy it.

## API documentation

Success: `{"ok": true, "data": ...}`. Failure: `{"ok": false, "error": "..."}`.
Every `POST` and `DELETE` needs the `X-CSRF-Token` header, taken from the
`csrf-token` meta tag of any page, together with the session cookie.

| Method and path | Body or query | Returns |
| --- | --- | --- |
| `POST /api/graph/bfs` | `{nodes, edges, start, destination?}` | steps, code, result |
| `POST /api/dp/fibonacci` | `{n}` | steps, code, result |
| `POST /api/tree/operations` | `{values, operation, new_values?, target?}` | steps, code, result |
| `POST /api/ai/explain` | `{algorithm, question, input?, step?}` | answer |
| `GET /api/ai/history` | `?algorithm=graph\|dp\|tree` | messages |
| `DELETE /api/ai/history` | `?algorithm=...` | cleared |
| `POST /api/quiz/generate` | `{topic, difficulty, count}` | quiz without answers, notice |
| `POST /api/quiz/submit` | `{quiz_id, answers}` | score, explanations, suggestion |
| `GET /api/progress` | | totals, topics, recent, recommendations |
| `POST /api/progress/complete` | `{algorithm, input}` | recorded |

Status codes: 200, 201, 400 invalid input, 403 CSRF, 404, 405, 413 too large,
429 rate limit, 500, 503 AI unavailable.

Example body for BFS:

```json
{"nodes": ["A", "B", "C"], "edges": [["A", "B"], ["B", "C"]],
 "start": "A", "destination": "C"}
```

`operation` is `insert`, `search`, `inorder`, `preorder` or `postorder`.
`values` is the existing tree in an order that rebuilds it.

## Algorithms and complexity

**Breadth First Search** keeps a FIFO queue and a `parent` map. A node is marked
when it is discovered, so it is queued once. Because nodes are processed in
order of distance, following `parent` links back from the destination gives a
shortest path in an unweighted graph. Time O(V + E), space O(V).

**Fibonacci tabulation** fills `table[i] = table[i-1] + table[i-2]` from the
bottom up.

| Approach | Time | Space |
| --- | --- | --- |
| Recursion | O(2^n) (more tightly, about O(1.618^n)) | O(n) call stack |
| Memoization | O(n) | O(n) |
| Tabulation | O(n) | O(n), reducible to O(1) with two variables |

**Binary Search Tree** stores smaller values on the left and larger on the
right; duplicates are ignored. Insert and search cost O(h), where the height h
is about log n for a balanced tree and n for a skewed one (try inserting
1, 2, 3, 4). Each traversal is O(n). Inorder traversal gives sorted output.

Complexities describe the algorithms. The visualizer also copies the state at
every step, which costs extra time and memory.

## Limits

20 nodes and 60 edges; n from 0 to 50; 31 tree nodes with values from -999 to
999; questions of up to 500 characters; 15 AI requests per minute per learner;
request bodies up to 32 KB.

## Security

API keys stay on the server, inputs are validated, state-changing requests need
a CSRF token, a Content Security Policy blocks inline scripts, AI text is shown
as plain text, quiz answers are not sent before submission, and user input is
never executed. `.env` and the database are in `.gitignore`.

Known limits: there are no accounts, so progress belongs to one browser and is
lost if its cookies are cleared. The rate limit is held in memory, per session,
so it protects against accidental overuse, not a determined attacker. Do not
host this publicly with your API key without adding authentication.

AI output is checked for shape, not truth. A generated question can have a
wrong answer key, and a tutor explanation can be mistaken.

## Testing

```bash
python -m pytest
```

The tests use an in-memory database and fake AI providers, so they need no
network or key. They cover the three algorithms (including a brute-force
shortest path comparison), the routes, CSRF, quiz scoring and AI failures.
They do not test the JavaScript.

## Screenshots

| Dashboard | BFS |
| --- | --- |
| ![Dashboard](docs/screenshots/dashboard.png) | ![BFS](docs/screenshots/graph.png) |

| Dynamic programming | Binary search tree |
| --- | --- |
| ![Fibonacci](docs/screenshots/dynamic-programming.png) | ![Tree](docs/screenshots/tree.png) |

![Quiz with built-in questions](docs/screenshots/quiz.png)

## Future improvements

- DFS and Dijkstra, using the same snapshot format
- BST deletion and a self-balancing (AVL) comparison
- User accounts so progress follows the learner
- Streaming tutor replies
- Database migrations and browser tests
