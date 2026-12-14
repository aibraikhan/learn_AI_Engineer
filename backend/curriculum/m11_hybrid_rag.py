"""Module 11: Production Hybrid RAG, pgvector & Qdrant Payload Filters."""

from __future__ import annotations

MODULE: dict = {
    "id": "m11-hybrid-rag",
    "order": 11,
    "code": "M11",
    "tier": "middle",
    "title": "Production Hybrid RAG, pgvector и Qdrant-фильтры",
    "subtitle": "Markdown-чанкинг, Cosine Vector Search, RRF, Reranking, верификация цитат, Qdrant Pre-Filtering и табличный RAG",
    "grade_unlocked": "L6: Middle: LLM & Hybrid RAG",
    "skills": [
        "Markdown-Aware Semantic Chunking",
        "Cosine Similarity & pgvector <=>",
        "BM25-Lite + Dense Reciprocal Rank Fusion",
        "Cross-Encoder Reranking & Deduplication",
        "Grounded RAG Prompting & Citation Verifier",
        "Qdrant Payload Pre-Filtering & Markdown Table RAG",
    ],
    "ai_setup_required": "optional_gemini_or_gguf",
    "boss": {
        "id": "boss-m11",
        "title": "NexusAI Hybrid RAG Retriever & Citation Engine",
        "workspace_dir": "student_workspace/nexus_ai/stage_7_rag",
        "xp_reward": 300,
        "deliverables": ["chunker.py", "hybrid_search.py"],
        "description_markdown": (
            "## Босс-проект M11 (Stage 7): NexusAI Hybrid RAG Engine\n\n"
            "Реализуйте полный RAG-движок для **NexusAI** в `student_workspace/nexus_ai/stage_7_rag/`:\n\n"
            "1. **`chunker.py`**:\n"
            "   - `chunk_markdown(text, doc_id, chunk_size=300, overlap=50)`: семантический чанкер, сохраняющий иерархию заголовков (`section`) и `chunk_id`.\n"
            "2. **`hybrid_search.py`**:\n"
            "   - `cosine_similarity(vec_a, vec_b)` и `dense_search(query_vec, chunks, top_k=5)` (семантика `pgvector <=>`).\n"
            "   - `keyword_search(query, chunks, top_k=5)`: лексический поиск (IDF-взвешенные совпадения терминов).\n"
            "   - `hybrid_rrf_search(query, chunks, embed_fn, k=60, top_k=5)`: объединение Sparse + Dense через Reciprocal Rank Fusion.\n"
            "   - `build_grounded_context(query, chunks, max_chars=2000)` и `verify_citations(answer, allowed_ids)`: защита от галлюцинаций ссылок.\n\n"
            "Внешние векторные БД и тяжёлые ML-библиотеки не требуются — алгоритмы работают на чистом Python + `math` и инъектируемой `embed_fn`."
        ),
        "notebook_blueprint": (
            "Нарисуйте конвейер Hybrid RAG: Markdown Docs -> Header-Aware Chunker -> "
            "[Dense Vector Search (pgvector <=>) || Sparse Keyword Search] -> RRF (1/(60+rank)) -> "
            "Rerank/Dedup -> Grounded Prompt [doc_id] -> LLM -> Citation Verifier."
        ),
        "test_code": '''import pytest

from chunker import chunk_markdown
from hybrid_search import (
    build_grounded_context,
    cosine_similarity,
    dense_search,
    hybrid_rrf_search,
    keyword_search,
    verify_citations,
)


def _toy_embed(text: str) -> list[float]:
    t = text.lower()
    return [
        float(t.count("vector") + t.count("pgvector") + t.count("embedding")),
        float(t.count("sql") + t.count("postgres") + t.count("index")),
        float(t.count("agent") + t.count("mcp") + t.count("tool")),
    ]


def test_chunk_markdown_preserves_sections_and_limits():
    md = (
        "# Architecture\\n\\n"
        "Pgvector stores embeddings efficiently.\\n\\n"
        "HNSW index speeds up vector search.\\n\\n"
        "## Security\\n\\n"
        "Always validate citations and redact PII."
    )
    chunks = chunk_markdown(md, doc_id="doc1", chunk_size=65, overlap=10)
    assert len(chunks) >= 2
    assert all(len(c["text"]) <= 65 for c in chunks)
    assert any(c["section"] == "Architecture" for c in chunks)
    assert any(c["section"] == "Architecture > Security" for c in chunks)


def test_hybrid_rrf_merges_sparse_and_dense():
    chunks = [
        {"id": "c1", "text": "pgvector HNSW index for fast vector embedding search", "embedding": _toy_embed("pgvector HNSW index for fast vector embedding search")},
        {"id": "c2", "text": "PostgreSQL B-tree SQL index tuning guide", "embedding": _toy_embed("PostgreSQL B-tree SQL index tuning guide")},
        {"id": "c3", "text": "MCP tool calling agent orchestration", "embedding": _toy_embed("MCP tool calling agent orchestration")},
    ]
    assert cosine_similarity([1.0, 0.0], [1.0, 0.0]) == pytest.approx(1.0)
    dense = dense_search(_toy_embed("pgvector embedding"), chunks, top_k=2)
    assert dense[0]["id"] == "c1"
    sparse = keyword_search("HNSW pgvector", chunks, top_k=2)
    assert sparse[0]["id"] == "c1"
    fused = hybrid_rrf_search("HNSW pgvector", chunks, embed_fn=_toy_embed, k=60, top_k=2)
    assert fused[0]["id"] == "c1"
    assert fused[0]["rrf_score"] > 0


def test_grounded_context_and_citation_verifier():
    selected = [
        {"id": "c1", "text": "Pgvector uses <=> for cosine distance."},
        {"id": "c2", "text": "RRF uses k=60 smoothing."},
    ]
    prompt = build_grounded_context("How does pgvector work?", selected, max_chars=500)
    assert "[c1]" in prompt and "[c2]" in prompt

    ok = verify_citations("Pgvector uses cosine distance [c1].", {"c1", "c2"})
    assert ok["is_grounded"] is True
    assert ok["valid_citations"] == ["c1"]
    assert ok["hallucinated_citations"] == []

    bad = verify_citations("See [c1] and invented [c99].", {"c1", "c2"})
    assert bad["is_grounded"] is False
    assert bad["hallucinated_citations"] == ["c99"]
''',
    },
    "lessons": [
        {
            "id": "m11-l1-markdown-chunker",
            "order": 1,
            "title": "Markdown-Aware Semantic Chunker с метаданными секций",
            "lesson_type": "python",
            "xp": 120,
            "estimated_minutes": 25,
            "difficulty": "advanced",
            "theory_markdown": (
                "### 20/80: Почему наивный `text[i:i+500]` ломает RAG\n\n"
                "Наивная нарезка фиксированным окном рвёт абзацы и отделяет заголовок (`## Pricing`) от таблицы под ним. "
                "В результате чанк теряет смысл, и эмбеддер не понимает, к чему относятся цифры.\n\n"
                "**Markdown-Aware Semantic Chunker** работает иначе:\n"
                "1. Отслеживает стек заголовков `#`, `##`, `###`, формируя иерархический путь `section` (например, `'API > Auth'`).\n"
                "2. Не смешивает разные секции в одном чанке.\n"
                "3. Нарезает по границам абзацев (`\\n\\n`) в пределах `chunk_size`, а слишком длинные абзацы режет скользящим окном с `overlap`."
            ),
            "worked_example_markdown": (
                "**Вход:** `doc_id = 'api'`, `chunk_size = 40`, `overlap = 10`, текст:\n"
                "```markdown\n"
                "# Auth\n\n"
                "Use Bearer tokens.\n\n"
                "## Refresh\n\n"
                "Tokens expire in 15m.\n"
                "```\n\n"
                "**Разбор по шагам:**\n"
                "1. Заголовок `# Auth` (уровень 1): стек `{1: 'Auth'}` → `section = 'Auth'`. Абзац `'Use Bearer tokens.'` (18 симв. <= 40) образует 1-й фрагмент.\n"
                "2. Заголовок `## Refresh` (уровень 2): стек `{1: 'Auth', 2: 'Refresh'}` → `section = 'Auth > Refresh'`. Секция сменилась, поэтому новый текст **никогда не склеивается** со старым чанком.\n"
                "3. Если бы дальше встретился `# Billing`, ключи `>= 1` удаляются из стека и остаётся `'Billing'`.\n"
                "4. Длинный абзац на 95 символов резался бы окном ширины `40` с шагом `40 - 10 = 30`: срезы `[0:40]`, `[30:70]`, `[60:95]`.\n\n"
                "**Ожидаемый вывод:**\n"
                "- `{'chunk_id': 'api#0', 'section': 'Auth', 'chunk_index': 0, 'text': 'Use Bearer tokens.'}`\n"
                "- `{'chunk_id': 'api#1', 'section': 'Auth > Refresh', 'chunk_index': 1, 'text': 'Tokens expire in 15m.'}`"
            ),
            "official_docs": {
                "title": "RAG Chunking Strategies — Structure-Aware Splitting",
                "url": "https://www.postgresql.org/docs/current/textsearch.html",
                "signature": "chunk_markdown(text, doc_id, chunk_size=300, overlap=50) -> list[dict]",
                "ru_explanation": "Привязка каждого чанка к `doc_id` и `section` позволяет позже делать citation-ссылки и фильтровать поиск по разделам.",
            },
            "notebook_prompt": {
                "note_number": "M11-01",
                "title": "Markdown-Aware Chunking",
                "what_to_draw": "Дерево Markdown (# -> ## -> ###) и превращение веток в чанки с полями {chunk_id, doc_id, section, text} без смешивания секций.",
                "why_it_matters": "Качество retrieval на 70% определяется качеством чанкинга: мусор на входе даёт мусор на выходе даже с лучшей LLM.",
            },
            "interview_trap": {
                "question": "Зачем нужен `overlap` между чанками и что будет, если сделать `overlap >= chunk_size`?",
                "ideal_answer": (
                    "`overlap` сохраняет смысловую связность на стыке соседних кусков текста, чтобы факт на границе не потерялся. "
                    "Если `overlap >= chunk_size`, шаг окна `chunk_size - overlap <= 0` приведёт к бесконечному циклу, поэтому нужна валидация."
                ),
            },
            "task_markdown": (
                "Реализуйте `chunk_markdown(text: str, doc_id: str, chunk_size: int = 300, overlap: int = 50) -> list[dict]`:\n\n"
                "**Правила:**\n"
                "1. Проверьте `chunk_size > 0` и `0 <= overlap < chunk_size` (иначе `ValueError`).\n"
                "2. Пройдите по строкам: заголовок `^(#{1,6})\\s+(.+)$` обновляет стек секций по уровню `#` (удаляя более глубокие уровни). "
                "`section` = `' > '.join(...)` по возрастанию уровней; до первого заголовка `section = 'root'`.\n"
                "3. Текст внутри каждой секции разбивается по абзацам (`\\n\\n`). Разные секции **никогда** не объединяются в один чанк.\n"
                "4. Абзацы собираются в чанк, пока их объединение через `'\\n\\n'` `<= chunk_size`. "
                "Если одиночный абзац длиннее `chunk_size`, нарежьте его окном длины `chunk_size` с шагом `chunk_size - overlap`.\n"
                "5. При переходе к следующему чанку в той же секции (если `overlap > 0`), можно перенести хвост предыдущего чанка длиной `overlap` (если вместе с новым абзацем не превышается `chunk_size`).\n"
                "6. Каждый элемент результата: `{'chunk_id': f'{doc_id}#{idx}', 'doc_id': doc_id, 'section': section, 'chunk_index': idx, 'text': chunk_text}` (только непустые чанки, везде `len(text) <= chunk_size`)."
            ),
            "starter_code": (
                "import re\n\n\n"
                "def chunk_markdown(\n"
                "    text: str,\n"
                "    doc_id: str,\n"
                "    chunk_size: int = 300,\n"
                "    overlap: int = 50,\n"
                ") -> list[dict]:\n"
                "    # Шаг 1: проверьте chunk_size > 0 и 0 <= overlap < chunk_size (иначе ValueError); пустой text -> []\n"
                "    # Шаг 2: разберите строки, обновляя стек заголовков уровня 1..6 и группируя абзацы по секциям\n"
                "    # Шаг 3: внутри каждой секции склеивайте абзацы <= chunk_size, а длинные абзацы режьте шагом chunk_size - overlap\n"
                "    # Шаг 4: пронумеруйте непустые чанки (chunk_id=f'{doc_id}#{idx}', chunk_index=idx)\n"
                "    raise NotImplementedError('Implement chunk_markdown')\n"
            ),
            "reference_solution": (
                "import re\n\n\n"
                "def _split_long_paragraph(para: str, chunk_size: int, overlap: int) -> list[str]:\n"
                "    if len(para) <= chunk_size:\n"
                "        return [para]\n"
                "    step = chunk_size - overlap\n"
                "    parts: list[str] = []\n"
                "    start = 0\n"
                "    while start < len(para):\n"
                "        part = para[start : start + chunk_size].strip()\n"
                "        if part:\n"
                "            parts.append(part)\n"
                "        if start + chunk_size >= len(para):\n"
                "            break\n"
                "        start += step\n"
                "    return parts\n\n\n"
                "def chunk_markdown(\n"
                "    text: str,\n"
                "    doc_id: str,\n"
                "    chunk_size: int = 300,\n"
                "    overlap: int = 50,\n"
                ") -> list[dict]:\n"
                "    if chunk_size <= 0:\n"
                "        raise ValueError('chunk_size must be > 0')\n"
                "    if overlap < 0 or overlap >= chunk_size:\n"
                "        raise ValueError('overlap must satisfy 0 <= overlap < chunk_size')\n"
                "    if not text or not text.strip():\n"
                "        return []\n\n"
                "    header_re = re.compile(r'^(#{1,6})\\s+(.+)$')\n"
                "    stack: dict[int, str] = {}\n"
                "    current_section = 'root'\n"
                "    sections: list[tuple[str, list[str]]] = []\n"
                "    buf: list[str] = []\n\n"
                "    for line in text.splitlines():\n"
                "        m = header_re.match(line.strip())\n"
                "        if m:\n"
                "            body = '\\n'.join(buf).strip()\n"
                "            if body:\n"
                "                sections.append((current_section, [p.strip() for p in re.split(r'\\n\\s*\\n', body) if p.strip()]))\n"
                "            buf = []\n"
                "            level = len(m.group(1))\n"
                "            title = m.group(2).strip()\n"
                "            for k in [k for k in stack if k >= level]:\n"
                "                del stack[k]\n"
                "            stack[level] = title\n"
                "            current_section = ' > '.join(stack[k] for k in sorted(stack))\n"
                "        else:\n"
                "            buf.append(line)\n\n"
                "    tail_body = '\\n'.join(buf).strip()\n"
                "    if tail_body:\n"
                "        sections.append((current_section, [p.strip() for p in re.split(r'\\n\\s*\\n', tail_body) if p.strip()]))\n\n"
                "    chunks: list[dict] = []\n"
                "    for sec_name, paragraphs in sections:\n"
                "        current = ''\n"
                "        for para in paragraphs:\n"
                "            if len(para) > chunk_size:\n"
                "                if current:\n"
                "                    chunks.append({'section': sec_name, 'text': current})\n"
                "                    current = ''\n"
                "                for piece in _split_long_paragraph(para, chunk_size, overlap):\n"
                "                    chunks.append({'section': sec_name, 'text': piece})\n"
                "                continue\n\n"
                "            candidate = f'{current}\\n\\n{para}' if current else para\n"
                "            if len(candidate) <= chunk_size:\n"
                "                current = candidate\n"
                "            else:\n"
                "                chunks.append({'section': sec_name, 'text': current})\n"
                "                tail = current[-overlap:].strip() if overlap > 0 else ''\n"
                "                if tail and len(f'{tail}\\n\\n{para}') <= chunk_size:\n"
                "                    current = f'{tail}\\n\\n{para}'\n"
                "                else:\n"
                "                    current = para\n"
                "        if current:\n"
                "            chunks.append({'section': sec_name, 'text': current})\n\n"
                "    return [\n"
                "        {\n"
                "            'chunk_id': f'{doc_id}#{idx}',\n"
                "            'doc_id': doc_id,\n"
                "            'section': c['section'],\n"
                "            'chunk_index': idx,\n"
                "            'text': c['text'],\n"
                "        }\n"
                "        for idx, c in enumerate(chunks)\n"
                "    ]\n"
            ),
            "test_code": (
                "import pytest\n"
                "from solution import chunk_markdown\n\n\n"
                "def test_preserves_header_hierarchy_and_metadata():\n"
                "    md = (\n"
                "        'Intro paragraph.\\n\\n'\n"
                "        '# Guide\\n\\n'\n"
                "        'Setup steps.\\n\\n'\n"
                "        '## Auth\\n\\n'\n"
                "        'Use API keys.'\n"
                "    )\n"
                "    res = chunk_markdown(md, doc_id='manual', chunk_size=200, overlap=20)\n"
                "    assert [c['section'] for c in res] == ['root', 'Guide', 'Guide > Auth']\n"
                "    assert res[0]['chunk_id'] == 'manual#0'\n"
                "    assert res[2]['chunk_index'] == 2\n\n\n"
                "def test_splits_long_paragraph_with_overlap():\n"
                "    long_text = '# Big\\n\\n' + ('abcdefghij' * 12)\n"
                "    res = chunk_markdown(long_text, doc_id='big', chunk_size=50, overlap=10)\n"
                "    assert len(res) >= 3\n"
                "    assert all(len(c['text']) <= 50 for c in res)\n"
                "    assert res[0]['text'][-10:] == res[1]['text'][:10]\n\n\n"
                "def test_invalid_params_raise():\n"
                "    with pytest.raises(ValueError):\n"
                "        chunk_markdown('hi', 'd', chunk_size=0)\n"
                "    with pytest.raises(ValueError):\n"
                "        chunk_markdown('hi', 'd', chunk_size=50, overlap=50)\n\n\n"
                "def test_empty_markdown_returns_empty_list():\n"
                "    assert chunk_markdown('   \\n\\n  ', 'empty') == []\n"
            ),
            "sql_setup": None,
            "hints": [
                {"level": 1, "penalty_pct": 15, "title": "Стек заголовков", "content": "Держите словарь `{level: title}`. При встрече заголовка уровня `L` удалите все ключи `>= L` и запишите `stack[L] = title`."},
                {"level": 2, "penalty_pct": 30, "title": "Нарезка длинного абзаца", "content": "Когда `len(para) > chunk_size`, используйте `step = chunk_size - overlap` и цикл `while start < len(para):`."},
                {"level": 3, "penalty_pct": 50, "title": "Нумерация чанков", "content": "Сначала соберите пары `(section, text)` по всем секциям, а в конце пронумеруйте `enumerate(chunks)` для `chunk_id` и `chunk_index`."},
            ],
        },
        {
            "id": "m11-l2-vector-cosine-pgvector",
            "order": 2,
            "title": "Dense Vector Math: Cosine Similarity и pgvector <=>",
            "lesson_type": "python",
            "xp": 130,
            "estimated_minutes": 20,
            "difficulty": "advanced",
            "theory_markdown": (
                "### 20/80: Как работает векторный поиск в `pgvector`\n\n"
                "Эмбеддинги представляют смысл текста в виде плотного вектора `float` (например, размерности 768 или 1536). "
                "В PostgreSQL с расширением **pgvector** оператор `<=>` вычисляет **cosine distance**:\n\n"
                "`cosine_distance(a, b) = 1.0 - cosine_similarity(a, b)`\n\n"
                "где `cosine_similarity(a, b) = dot(a, b) / (||a|| * ||b||)`. Чем меньше `distance` (ближе к `0.0`), тем ближе смысл.\n"
                "Знание этой математики на чистом `math` позволяет отлаживать индекс `HNSW`/`IVFFlat` и писать unit-тесты без поднятого Postgres."
            ),
            "worked_example_markdown": (
                "**Вход:** запрос `q = [3.0, 4.0]` (длина `||q|| = sqrt(9 + 16) = 5.0`), `min_similarity = 0.5`, записи:\n"
                "- `A`: `[3.0, 4.0]` (`||A|| = 5.0`)\n"
                "- `B`: `[0.0, 5.0]` (`||B|| = 5.0`)\n"
                "- `C`: `[-3.0, -4.0]` (`||C|| = 5.0`)\n\n"
                "**Разбор по шагам:**\n"
                "1. Для `A`: `dot = 3*3 + 4*4 = 25` → `similarity = 25 / (5 * 5) = 1.0` → `distance = 1.0 - 1.0 = 0.0`.\n"
                "2. Для `B`: `dot = 3*0 + 4*5 = 20` → `similarity = 20 / 25 = 0.8` → `distance = 1.0 - 0.8 = 0.2`.\n"
                "3. Для `C`: `dot = -25` → `similarity = -1.0 < 0.5` → отфильтровывается по `min_similarity`.\n"
                "4. Сортируем оставшихся по `(distance, id)` по возрастанию.\n\n"
                "**Ожидаемый вывод:** `[{'id': 'A', 'similarity': 1.0, 'distance': 0.0, ...}, {'id': 'B', 'similarity': 0.8, 'distance': 0.2, ...}]`."
            ),
            "official_docs": {
                "title": "pgvector — Cosine Distance (<=>) & HNSW",
                "url": "https://github.com/pgvector/pgvector#querying",
                "signature": "SELECT id, 1 - (embedding <=> $1) AS similarity FROM chunks ORDER BY embedding <=> $1 LIMIT 5;",
                "ru_explanation": "В pgvector индекс `vector_cosine_ops` ускоряет именно оператор `<=>` (меньше = ближе), а `1 - distance` переводит его в привычную схожесть от -1 до 1.",
            },
            "notebook_prompt": {
                "note_number": "M11-02",
                "title": "Cosine Similarity & pgvector <=>",
                "what_to_draw": "Два вектора под углом theta, формулу dot/(||a||*||b||) и шкалу pgvector distance: 0.0 (идентично) -> 1.0 (ортогонально) -> 2.0 (противоположно).",
                "why_it_matters": "Классический вопрос на собеседовании: разница между cosine similarity, dot product и L2 distance.",
            },
            "interview_trap": {
                "question": "Когда `cosine_similarity` и `dot_product` дают одинаковый порядок ранжирования?",
                "ideal_answer": (
                    "Когда все векторы L2-нормализованы (`||v|| == 1`). Тогда `dot(a, b) == cosine_similarity(a, b)`, "
                    "и можно использовать более быстрый inner product (`<#>` в pgvector)."
                ),
            },
            "task_markdown": (
                "Реализуйте две функции на чистом Python (`math`):\n\n"
                "1. `cosine_similarity(vec_a: list[float], vec_b: list[float]) -> float`:\n"
                "   - Если векторы пустые или их длины не совпадают — выбросите `ValueError`.\n"
                "   - Если норма любого из векторов равна `0.0`, верните `0.0`.\n"
                "   - Иначе верните `sum(a * b) / (sqrt(sum(a^2)) * sqrt(sum(b^2)))`.\n\n"
                "2. `pgvector_cosine_search(query_vec: list[float], records: list[dict], top_k: int = 3, min_similarity: float | None = None) -> list[dict]`:\n"
                "   - Каждый элемент `records`: `{'id': str, 'embedding': list[float], 'content': str}`.\n"
                "   - Вычислите `similarity` и `distance = 1.0 - similarity`.\n"
                "   - Отфильтруйте записи с `similarity < min_similarity`, если `min_similarity is not None`.\n"
                "   - Отсортируйте по возрастанию `distance` (при равенстве — по `id` по возрастанию) и верните до `top_k` словарей вида `{'id': ..., 'content': ..., 'similarity': ..., 'distance': ...}`."
            ),
            "starter_code": (
                "import math\n\n\n"
                "def cosine_similarity(vec_a: list[float], vec_b: list[float]) -> float:\n"
                "    # Шаг 1: проверьте, что векторы не пусты и имеют одинаковую длину (иначе ValueError)\n"
                "    # Шаг 2: вычислите нормы norm_a и norm_b через math.sqrt; при нулевой норме верните 0.0\n"
                "    # Шаг 3: посчитайте скалярное произведение sum(a * b) и разделите на (norm_a * norm_b)\n"
                "    raise NotImplementedError('Implement cosine_similarity')\n\n\n"
                "def pgvector_cosine_search(\n"
                "    query_vec: list[float],\n"
                "    records: list[dict],\n"
                "    top_k: int = 3,\n"
                "    min_similarity: float | None = None,\n"
                ") -> list[dict]:\n"
                "    # Шаг 1: для каждой записи посчитайте sim = cosine_similarity(...) и отсеките по min_similarity\n"
                "    # Шаг 2: сохраните similarity и distance = 1.0 - sim\n"
                "    # Шаг 3: отсортируйте по (distance, id) и верните срез [:top_k]\n"
                "    raise NotImplementedError('Implement pgvector_cosine_search')\n"
            ),
            "reference_solution": (
                "import math\n\n\n"
                "def cosine_similarity(vec_a: list[float], vec_b: list[float]) -> float:\n"
                "    if not vec_a or len(vec_a) != len(vec_b):\n"
                "        raise ValueError('Vectors must be non-empty and have equal dimensions')\n"
                "    norm_a = math.sqrt(sum(x * x for x in vec_a))\n"
                "    norm_b = math.sqrt(sum(y * y for y in vec_b))\n"
                "    if norm_a == 0.0 or norm_b == 0.0:\n"
                "        return 0.0\n"
                "    dot = sum(a * b for a, b in zip(vec_a, vec_b))\n"
                "    return dot / (norm_a * norm_b)\n\n\n"
                "def pgvector_cosine_search(\n"
                "    query_vec: list[float],\n"
                "    records: list[dict],\n"
                "    top_k: int = 3,\n"
                "    min_similarity: float | None = None,\n"
                ") -> list[dict]:\n"
                "    scored: list[dict] = []\n"
                "    for rec in records:\n"
                "        sim = cosine_similarity(query_vec, rec['embedding'])\n"
                "        if min_similarity is not None and sim < min_similarity:\n"
                "            continue\n"
                "        scored.append(\n"
                "            {\n"
                "                'id': rec['id'],\n"
                "                'content': rec['content'],\n"
                "                'similarity': sim,\n"
                "                'distance': 1.0 - sim,\n"
                "            }\n"
                "        )\n"
                "    scored.sort(key=lambda r: (r['distance'], r['id']))\n"
                "    return scored[:top_k]\n"
            ),
            "test_code": (
                "import pytest\n"
                "from solution import cosine_similarity, pgvector_cosine_search\n\n\n"
                "def test_cosine_similarity_identical_orthogonal_opposite():\n"
                "    assert cosine_similarity([1.0, 2.0], [2.0, 4.0]) == pytest.approx(1.0)\n"
                "    assert cosine_similarity([1.0, 0.0], [0.0, 1.0]) == pytest.approx(0.0)\n"
                "    assert cosine_similarity([1.0, 0.0], [-1.0, 0.0]) == pytest.approx(-1.0)\n"
                "    assert cosine_similarity([0.0, 0.0], [1.0, 1.0]) == 0.0\n\n\n"
                "def test_cosine_similarity_dimension_mismatch_raises():\n"
                "    with pytest.raises(ValueError):\n"
                "        cosine_similarity([1.0, 2.0], [1.0])\n"
                "    with pytest.raises(ValueError):\n"
                "        cosine_similarity([], [])\n\n\n"
                "def test_pgvector_cosine_search_ordering_and_threshold():\n"
                "    records = [\n"
                "        {'id': 'd1', 'embedding': [0.0, 1.0], 'content': 'orthogonal'},\n"
                "        {'id': 'd2', 'embedding': [1.0, 0.0], 'content': 'exact'},\n"
                "        {'id': 'd3', 'embedding': [0.8, 0.6], 'content': 'close'},\n"
                "    ]\n"
                "    res = pgvector_cosine_search([1.0, 0.0], records, top_k=2, min_similarity=0.5)\n"
                "    assert [r['id'] for r in res] == ['d2', 'd3']\n"
                "    assert res[0]['distance'] == pytest.approx(0.0)\n"
                "    assert res[1]['similarity'] == pytest.approx(0.8)\n\n\n"
                "def test_pgvector_search_tie_breaks_by_id():\n"
                "    records = [\n"
                "        {'id': 'b', 'embedding': [1.0, 0.0], 'content': 'B'},\n"
                "        {'id': 'a', 'embedding': [1.0, 0.0], 'content': 'A'},\n"
                "    ]\n"
                "    res = pgvector_cosine_search([1.0, 0.0], records, top_k=2)\n"
                "    assert [r['id'] for r in res] == ['a', 'b']\n"
            ),
            "sql_setup": None,
            "hints": [
                {"level": 1, "penalty_pct": 15, "title": "Защита от деления на ноль", "content": "Если `norm_a == 0.0` или `norm_b == 0.0`, сразу верните `0.0` до деления."},
                {"level": 2, "penalty_pct": 30, "title": "Сортировка как в pgvector", "content": "Сортируйте по ключу `(r['distance'], r['id'])`, где `distance = 1.0 - similarity`."},
                {"level": 3, "penalty_pct": 50, "title": "Фильтр порога", "content": "Проверку `if min_similarity is not None and sim < min_similarity: continue` выполняйте до добавления в список."},
            ],
        },
        {
            "id": "m11-l3-reciprocal-rank-fusion",
            "order": 3,
            "title": "Hybrid Search: Sparse + Dense и Reciprocal Rank Fusion (RRF)",
            "lesson_type": "python",
            "xp": 140,
            "estimated_minutes": 25,
            "difficulty": "advanced",
            "theory_markdown": (
                "### 20/80: Зачем объединять BM25 и Vector Search через RRF\n\n"
                "Векторный поиск отлично ловит синонимы (*'как продлить подписку'* -> *'billing renewal'*), но промахивается по точным кодам ошибок (`ERR_409_CONFLICT`, `CVE-2026-101`, артикулам).\n"
                "Лексический поиск (**BM25 / PostgreSQL `tsvector`**) идеально ищет точные токены, но не понимает перефразировки.\n\n"
                "**Reciprocal Rank Fusion (RRF)** — золотой стандарт слияния разнородных ранжирований (у них несовместимые шкалы score!):\n\n"
                "`RRF_score(d) = sum_{r in rankings} 1 / (k + rank_r(d))`, где `k = 60` (сглаживание) и `rank` начинается с `1`.\n\n"
                "Документ, попавший в топ сразу обоих поисков, получает максимальный суммарный балл."
            ),
            "worked_example_markdown": (
                "**1. Числовой пример `keyword_search` (IDF-взвешивание):**\n"
                "Пусть в базе `N = 3` документа, а запрос `'err_42 timeout'`:\n"
                "- `'timeout'` есть в `df = 2` доках → `idf = 1 + ln((3+1)/(2+1)) = 1 + ln(4/3) ≈ 1.288`.\n"
                "- Редкий токен `'err_42'` есть лишь в `df = 1` доке → `idf = 1 + ln((3+1)/(1+1)) = 1 + ln(2) ≈ 1.693` (весит больше!).\n\n"
                "**2. Числовой пример `reciprocal_rank_fusion` (`k = 60`):**\n"
                "- Dense ранжирование: `['c2', 'c1', 'c3']` (ранги `c2=1, c1=2, c3=3`)\n"
                "- Sparse ранжирование: `['c1', 'c4', 'c2']` (ранги `c1=1, c4=2, c2=3`)\n\n"
                "Считаем сумму `1 / (60 + rank)`:\n"
                "- `c1`: `1/(60+2) + 1/(60+1) = 0.01613 + 0.01639 = 0.03252` → **1 место!**\n"
                "- `c2`: `1/(60+1) + 1/(60+3) = 0.01639 + 0.01587 = 0.03226` → **2 место**\n"
                "- `c4`: `1/(60+2) = 0.01613`, `c3`: `1/(60+3) = 0.01587`.\n\n"
                "**Ожидаемый вывод:** порядок `['c1', 'c2', 'c4', 'c3']` — `c1` победил, потому что попал в топ обоих списков."
            ),
            "official_docs": {
                "title": "Reciprocal Rank Fusion (Cormack et al.) & Hybrid Search",
                "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/rrf.html",
                "signature": "score = sum(1.0 / (k + rank) for rank in ranks_1_based), k=60",
                "ru_explanation": "RRF использует только порядковые ранги (1, 2, 3...), поэтому не нужно нормализовать косинусную близость [0..1] с неограниченным BM25 score.",
            },
            "notebook_prompt": {
                "note_number": "M11-03",
                "title": "Reciprocal Rank Fusion (RRF)",
                "what_to_draw": "Два списка [Dense Rank] и [BM25 Rank] -> Формула 1/(60+rank) -> Объединённый Top-K рейтинг.",
                "why_it_matters": "Гибридный поиск с RRF в среднем поднимает recall@5 на 15–25% по сравнению с чистым vector search.",
            },
            "interview_trap": {
                "question": "Почему нельзя просто сложить `bm25_score + cosine_similarity` без RRF?",
                "ideal_answer": (
                    "У BM25 и cosine similarity разные распределения и диапазоны: BM25 не ограничен сверху (может быть 12.5), "
                    "а cosine лежит в [-1, 1]. Простое сложение сделает BM25 доминирующим; RRF зависит только от позиций (ranks)."
                ),
            },
            "task_markdown": (
                "Реализуйте две функции:\n\n"
                "1. `keyword_search(query: str, docs: list[dict], top_k: int = 5) -> list[dict]`:\n"
                "   - Токенизируйте текст через `re.findall(r'\\w+', text.lower())`.\n"
                "   - Для каждого уникального токена запроса `t` посчитайте `df` (в скольких документах из `docs` встречается `t`) и `idf = 1.0 + math.log((N + 1) / (df + 1))` (где `N = len(docs)`).\n"
                "   - Балл документа `doc` (`{'id': str, 'content': str}`): сумма по уникальным токенам запроса `tf * idf`, где `tf` — число вхождений токена в токены `doc['content']`.\n"
                "   - Исключите документы с `score <= 0`, отсортируйте по убыванию `score` (при равенстве — `id` по возрастанию) и верните до `top_k` словарей `{'id': doc['id'], 'score': score}`.\n\n"
                "2. `reciprocal_rank_fusion(ranked_lists: list[list[str]], k: int = 60, top_n: int | None = None) -> list[dict]`:\n"
                "   - `ranked_lists` — список ранжированных списков `doc_id` (1-based `rank = 1, 2, ...`).\n"
                "   - Если один `doc_id` встретился в одном списке повторно, учитывается только его первый (наилучший) ранг.\n"
                "   - Накапливает `1.0 / (k + rank)` для каждого `doc_id`.\n"
                "   - Возвращает список `{'id': doc_id, 'rrf_score': score}`, отсортированный по убыванию `rrf_score` (при равенстве — `id` по возрастанию), обрезанный до `top_n` (если задано)."
            ),
            "starter_code": (
                "import math\n"
                "import re\n\n\n"
                "def keyword_search(query: str, docs: list[dict], top_k: int = 5) -> list[dict]:\n"
                "    # Шаг 1: токенизируйте query в множество уникальных слов; если пусто или нет docs -> []\n"
                "    # Шаг 2: посчитайте df по документам и сумму tf * (1 + math.log((N + 1) / (df + 1)))\n"
                "    # Шаг 3: оставьте score > 0, отсортируйте по (-score, id) и верните [:top_k]\n"
                "    raise NotImplementedError('Implement keyword_search')\n\n\n"
                "def reciprocal_rank_fusion(\n"
                "    ranked_lists: list[list[str]],\n"
                "    k: int = 60,\n"
                "    top_n: int | None = None,\n"
                ") -> list[dict]:\n"
                "    # Шаг 1: для каждого списка идите с rank=1 (игнорируя дубли в рамках одного списка через seen)\n"
                "    # Шаг 2: прибавляйте 1.0 / (k + rank) к общему баллу каждого doc_id\n"
                "    # Шаг 3: отсортируйте по (-rrf_score, id) и обрежьте до top_n (если задано)\n"
                "    raise NotImplementedError('Implement reciprocal_rank_fusion')\n"
            ),
            "reference_solution": (
                "import math\n"
                "import re\n\n\n"
                "def _tokenize(text: str) -> list[str]:\n"
                "    return re.findall(r'\\w+', text.lower())\n\n\n"
                "def keyword_search(query: str, docs: list[dict], top_k: int = 5) -> list[dict]:\n"
                "    q_tokens = set(_tokenize(query))\n"
                "    if not q_tokens or not docs:\n"
                "        return []\n\n"
                "    n_docs = len(docs)\n"
                "    doc_tokens_list = [_tokenize(d.get('content', '')) for d in docs]\n"
                "    df = {t: sum(1 for toks in doc_tokens_list if t in toks) for t in q_tokens}\n\n"
                "    results: list[dict] = []\n"
                "    for doc, toks in zip(docs, doc_tokens_list):\n"
                "        score = 0.0\n"
                "        for t in q_tokens:\n"
                "            tf = toks.count(t)\n"
                "            if tf > 0:\n"
                "                idf = 1.0 + math.log((n_docs + 1) / (df[t] + 1))\n"
                "                score += tf * idf\n"
                "        if score > 0.0:\n"
                "            results.append({'id': doc['id'], 'score': score})\n\n"
                "    results.sort(key=lambda r: (-r['score'], r['id']))\n"
                "    return results[:top_k]\n\n\n"
                "def reciprocal_rank_fusion(\n"
                "    ranked_lists: list[list[str]],\n"
                "    k: int = 60,\n"
                "    top_n: int | None = None,\n"
                ") -> list[dict]:\n"
                "    if k < 0:\n"
                "        raise ValueError('k must be >= 0')\n"
                "    scores: dict[str, float] = {}\n"
                "    for rlist in ranked_lists:\n"
                "        seen: set[str] = set()\n"
                "        for rank_idx, doc_id in enumerate(rlist, start=1):\n"
                "            if doc_id in seen:\n"
                "                continue\n"
                "            seen.add(doc_id)\n"
                "            scores[doc_id] = scores.get(doc_id, 0.0) + 1.0 / (k + rank_idx)\n\n"
                "    fused = [{'id': doc_id, 'rrf_score': sc} for doc_id, sc in scores.items()]\n"
                "    fused.sort(key=lambda r: (-r['rrf_score'], r['id']))\n"
                "    return fused[:top_n] if top_n is not None else fused\n"
            ),
            "test_code": (
                "import pytest\n"
                "from solution import keyword_search, reciprocal_rank_fusion\n\n\n"
                "def test_keyword_search_idf_prefers_rare_exact_match():\n"
                "    docs = [\n"
                "        {'id': 'd1', 'content': 'server error happened during login'},\n"
                "        {'id': 'd2', 'content': 'server error ERR_409_CONFLICT in payment'},\n"
                "        {'id': 'd3', 'content': 'server ok'},\n"
                "    ]\n"
                "    res = keyword_search('server ERR_409_CONFLICT', docs, top_k=2)\n"
                "    assert res[0]['id'] == 'd2'\n"
                "    assert res[0]['score'] > res[1]['score']\n\n\n"
                "def test_rrf_boosts_documents_in_both_lists():\n"
                "    dense = ['d1', 'd2', 'd3']\n"
                "    sparse = ['d3', 'd1', 'd4']\n"
                "    fused = reciprocal_rank_fusion([dense, sparse], k=60)\n"
                "    # d1: 1/61 + 1/62, d3: 1/63 + 1/61 -> d1 > d3 > d2 > d4\n"
                "    assert [x['id'] for x in fused] == ['d1', 'd3', 'd2', 'd4']\n"
                "    assert fused[0]['rrf_score'] == pytest.approx(1 / 61 + 1 / 62)\n\n\n"
                "def test_rrf_deduplicates_within_single_list_and_top_n():\n"
                "    fused = reciprocal_rank_fusion([['a', 'a', 'b']], k=60, top_n=1)\n"
                "    assert len(fused) == 1\n"
                "    assert fused[0]['id'] == 'a'\n"
                "    assert fused[0]['rrf_score'] == pytest.approx(1 / 61)\n\n\n"
                "def test_keyword_search_empty_or_no_match():\n"
                "    docs = [{'id': 'd1', 'content': 'alpha beta'}]\n"
                "    assert keyword_search('gamma', docs) == []\n"
                "    assert keyword_search('', docs) == []\n"
            ),
            "sql_setup": None,
            "hints": [
                {"level": 1, "penalty_pct": 15, "title": "Учёт повторов в одном списке", "content": "Внутри цикла по каждому списку держите `seen: set[str]`, чтобы `doc_id` не получил двойной вклад из одного списка."},
                {"level": 2, "penalty_pct": 30, "title": "Нумерация с единицы", "content": "Используйте `enumerate(rlist, start=1)` для вычисления `1.0 / (k + rank)`."},
                {"level": 3, "penalty_pct": 50, "title": "Детерминированная сортировка", "content": "Сортируйте по `(-item['rrf_score'], item['id'])` — это гарантирует стабильный порядок при равных баллах."},
            ],
        },
        {
            "id": "m11-l4-rerank-dedup",
            "order": 4,
            "title": "Cross-Encoder Reranking, порог релевантности и дедупликация",
            "lesson_type": "python",
            "xp": 150,
            "estimated_minutes": 25,
            "difficulty": "advanced",
            "theory_markdown": (
                "### 20/80: Второй этап RAG — Reranking и очистка шума\n\n"
                "Bi-encoder (обычный embedding) кодирует запрос и документ **по отдельности**, поэтому быстр, но груб. "
                "**Cross-Encoder Reranker** берёт топ-20 кандидатов после RRF и оценивает пару `(query, chunk)` совместно, давая точный score релевантности.\n\n"
                "Но после reranking остаются две проблемы:\n"
                "1. **Low-signal noise**: если в базе вообще нет ответа, топ-5 всё равно вернётся — нужен отсекающий порог `min_score`.\n"
                "2. **Overlapping neighbors**: из-за `overlap` или копипаста в документации соседние чанки часто дублируют друг друга — нужна дедупликация (например, по токенному **Jaccard similarity**)."
            ),
            "worked_example_markdown": (
                "**Вход:** `min_score = 0.5`, `similarity_threshold = 0.75`, `top_k = 2`, кандидаты после `scorer_fn`:\n"
                "- `c1`: `'redis cache ttl setup guide'` (`score = 0.90`)\n"
                "- `c2`: `'redis cache ttl setup'` (`score = 0.85`)\n"
                "- `c3`: `'postgres hnsw index'` (`score = 0.70`)\n"
                "- `c4`: `'unrelated weather note'` (`score = 0.20`)\n\n"
                "**Разбор по шагам:**\n"
                "1. Порог `score >= 0.5` отбрасывает `c4` (`0.20`). Остаётся порядок `[c1, c2, c3]`.\n"
                "2. Берём `c1` (`{'redis', 'cache', 'ttl', 'setup', 'guide'}` — 5 слов).\n"
                "3. Проверяем `c2` (`{'redis', 'cache', 'ttl', 'setup'}` — 4 слова): пересечение `4`, объединение `5`, `Jaccard = 4 / 5 = 0.80 >= 0.75` → **дубль, пропускаем!**\n"
                "4. Проверяем `c3` vs `c1`: `Jaccard = 0 / 8 = 0.0 < 0.75` → **принимаем!** Набрано `top_k = 2`.\n\n"
                "**Ожидаемый вывод:** `[{'id': 'c1', ..., 'rerank_score': 0.90}, {'id': 'c3', ..., 'rerank_score': 0.70}]` (исходные словари не мутированы)."
            ),
            "official_docs": {
                "title": "Two-Stage Retrieval: Bi-Encoder + Cross-Encoder Reranking",
                "url": "https://www.sbert.net/examples/applications/retrieve_rerank/README.html",
                "signature": "rerank_and_filter(query, candidates, scorer_fn, min_score=0.35, similarity_threshold=0.8, top_k=5)",
                "ru_explanation": "Двухэтапный поиск (Retrieve 20–50 -> Rerank & Deduplicate to Top-5) экономит токены контекста и снижает вероятность отвлечения модели шумом.",
            },
            "notebook_prompt": {
                "note_number": "M11-04",
                "title": "Two-Stage Retrieval & Dedup",
                "what_to_draw": "Воронку: Top-50 RRF -> Cross-Encoder Scorer -> Threshold Filter (>= min_score) -> Jaccard Dedup -> Top-5 Clean Context.",
                "why_it_matters": "Передача дублей или нерелевантного мусора в промпт вызывает эффект 'Lost in the Middle' и увеличивает стоимость.",
            },
            "interview_trap": {
                "question": "Почему Cross-Encoder не используют для поиска по всей базе из 1 миллиона чанков?",
                "ideal_answer": (
                    "Cross-Encoder требует прогона пары `(query, chunk)` через трансформер в реальном времени (нельзя предвычислить вектор чанка заранее). "
                    "Это O(N) тяжёлых инференсов на каждый запрос, поэтому его ставят только поверх быстрого Top-20..50 Bi-encoder / RRF отбора."
                ),
            },
            "task_markdown": (
                "Реализуйте `rerank_and_filter`:\n\n"
                "```python\n"
                "def rerank_and_filter(\n"
                "    query: str,\n"
                "    candidates: list[dict],\n"
                "    scorer_fn: Callable[[str, str], float],\n"
                "    min_score: float = 0.35,\n"
                "    similarity_threshold: float = 0.8,\n"
                "    top_k: int = 5,\n"
                ") -> list[dict]:\n"
                "```\n\n"
                "**Правила:**\n"
                "1. Для каждого кандидата `{'id': str, 'content': str, ...}` вычислите `score = float(scorer_fn(query, c['content']))`.\n"
                "2. Отбросьте кандидатов, у которых `score < min_score`.\n"
                "3. Отсортируйте оставшихся по убыванию `score` (при равенстве — по `id` по возрастанию).\n"
                "4. Идите по отсортированному списку и добавляйте кандидата в результат, если его **Jaccard similarity** по множеству слов (`re.findall(r'\\w+', content.lower())`) со **всеми уже принятыми** кандидатами строго меньше `similarity_threshold`.\n"
                "   - Если оба множества слов пустые, Jaccard = `1.0`.\n"
                "5. Для каждого принятого кандидата верните копию словаря с добавленным полем `'rerank_score': score`, не более `top_k` штук."
            ),
            "starter_code": (
                "import re\n"
                "from typing import Callable\n\n\n"
                "def rerank_and_filter(\n"
                "    query: str,\n"
                "    candidates: list[dict],\n"
                "    scorer_fn: Callable[[str, str], float],\n"
                "    min_score: float = 0.35,\n"
                "    similarity_threshold: float = 0.8,\n"
                "    top_k: int = 5,\n"
                ") -> list[dict]:\n"
                "    # Шаг 1: оцените каждого кандидата через scorer_fn(query, content) и отфильтруйте score < min_score\n"
                "    # Шаг 2: отсортируйте прошедших по (-score, id), создавая копии dict(c) с полем 'rerank_score'\n"
                "    # Шаг 3: набирайте кандидатов до top_k, пропуская тех, у кого Jaccard по словам >= similarity_threshold с уже принятыми\n"
                "    raise NotImplementedError('Implement rerank_and_filter')\n"
            ),
            "reference_solution": (
                "import re\n"
                "from typing import Callable\n\n\n"
                "def _word_set(text: str) -> set[str]:\n"
                "    return set(re.findall(r'\\w+', text.lower()))\n\n\n"
                "def _jaccard(a: set[str], b: set[str]) -> float:\n"
                "    if not a and not b:\n"
                "        return 1.0\n"
                "    union = a | b\n"
                "    return len(a & b) / len(union) if union else 0.0\n\n\n"
                "def rerank_and_filter(\n"
                "    query: str,\n"
                "    candidates: list[dict],\n"
                "    scorer_fn: Callable[[str, str], float],\n"
                "    min_score: float = 0.35,\n"
                "    similarity_threshold: float = 0.8,\n"
                "    top_k: int = 5,\n"
                ") -> list[dict]:\n"
                "    scored: list[tuple[float, str, dict]] = []\n"
                "    for c in candidates:\n"
                "        score = float(scorer_fn(query, c.get('content', '')))\n"
                "        if score >= min_score:\n"
                "            item = dict(c)\n"
                "            item['rerank_score'] = score\n"
                "            scored.append((score, str(c.get('id', '')), item))\n\n"
                "    scored.sort(key=lambda x: (-x[0], x[1]))\n\n"
                "    accepted: list[dict] = []\n"
                "    accepted_tokens: list[set[str]] = []\n"
                "    for _, _, item in scored:\n"
                "        if len(accepted) >= top_k:\n"
                "            break\n"
                "        toks = _word_set(item.get('content', ''))\n"
                "        if any(_jaccard(toks, prev) >= similarity_threshold for prev in accepted_tokens):\n"
                "            continue\n"
                "        accepted.append(item)\n"
                "        accepted_tokens.append(toks)\n\n"
                "    return accepted\n"
            ),
            "test_code": (
                "from solution import rerank_and_filter\n\n\n"
                "def test_filters_below_threshold_and_sorts():\n"
                "    cands = [\n"
                "        {'id': 'c1', 'content': 'noise text'},\n"
                "        {'id': 'c2', 'content': 'exact postgres answer'},\n"
                "        {'id': 'c3', 'content': 'partial postgres hint'},\n"
                "    ]\n"
                "    scores = {'noise text': 0.2, 'exact postgres answer': 0.92, 'partial postgres hint': 0.6}\n"
                "    res = rerank_and_filter('postgres', cands, lambda q, t: scores[t], min_score=0.5, top_k=5)\n"
                "    assert [r['id'] for r in res] == ['c2', 'c3']\n"
                "    assert res[0]['rerank_score'] == 0.92\n\n\n"
                "def test_deduplicates_near_identical_chunks():\n"
                "    cands = [\n"
                "        {'id': 'c1', 'content': 'pgvector supports hnsw and ivfflat indexes'},\n"
                "        {'id': 'c2', 'content': 'pgvector supports hnsw and ivfflat index'},\n"
                "        {'id': 'c3', 'content': 'completely different redis cache topic'},\n"
                "    ]\n"
                "    scores = {cands[0]['content']: 0.95, cands[1]['content']: 0.90, cands[2]['content']: 0.70}\n"
                "    res = rerank_and_filter('q', cands, lambda q, t: scores[t], min_score=0.3, similarity_threshold=0.7, top_k=5)\n"
                "    assert [r['id'] for r in res] == ['c1', 'c3']\n\n\n"
                "def test_respects_top_k_and_does_not_mutate_input():\n"
                "    cands = [\n"
                "        {'id': 'a', 'content': 'alpha one'},\n"
                "        {'id': 'b', 'content': 'beta two'},\n"
                "        {'id': 'c', 'content': 'gamma three'},\n"
                "    ]\n"
                "    res = rerank_and_filter('q', cands, lambda q, t: 0.8, min_score=0.5, top_k=2)\n"
                "    assert len(res) == 2\n"
                "    assert 'rerank_score' not in cands[0]\n\n\n"
                "def test_empty_or_all_filtered_out():\n"
                "    assert rerank_and_filter('q', [{'id': '1', 'content': 'low'}], lambda q, t: 0.1, min_score=0.5) == []\n"
            ),
            "sql_setup": None,
            "hints": [
                {"level": 1, "penalty_pct": 15, "title": "Сначала оценка и фильтр", "content": "Соберите кандидатов с `score >= min_score` и отсортируйте по `(-score, id)` до дедупликации, чтобы выживали лучшие версии."},
                {"level": 2, "penalty_pct": 30, "title": "Коэффициент Жаккара", "content": "`jaccard = len(a & b) / len(a | b)`. Если `jaccard >= similarity_threshold`, пропускайте дубль."},
                {"level": 3, "penalty_pct": 50, "title": "Сохранение копии", "content": "Создавайте `dict(c)` перед добавлением `'rerank_score'`, чтобы не мутировать входные словари."},
            ],
        },
        {
            "id": "m11-l5-grounded-citations",
            "order": 5,
            "title": "Grounded RAG Prompt Assembler и Citation Verifier",
            "lesson_type": "python",
            "xp": 160,
            "estimated_minutes": 30,
            "difficulty": "advanced",
            "theory_markdown": (
                "### 20/80: Защита от галлюцинаций в ответах RAG\n\n"
                "Даже с идеальным retriever'ом LLM может додумать факт из предобучения и поставить фейковую ссылку `[doc99]` или ответить уверенно при пустом контексте.\n\n"
                "Production-паттерн **Grounded RAG**:\n"
                "1. **Assembler (`build_grounded_prompt`)**: нумерует каждый чанк тегом `[doc_id]` в пределах бюджета символов и явно инструктирует модель отвечать *только* по источникам, иначе говорить `'I don't know'`.\n"
                "2. **Post-check (`verify_citations`)**: парсит все `[id]` из ответа модели, сверяет с белым списком `allowed_doc_ids` и отлавливает `hallucinated_citations` (выдуманные ID) или ответы без каких-либо ссылок/отказа."
            ),
            "worked_example_markdown": (
                "**Вход для `verify_citations`:** `allowed_doc_ids = {'doc1', 'doc2'}`.\n\n"
                "- **Кейс A (выдуманная ссылка):** `answer = 'Лимит 100 RPS [doc1], кэш 5м [doc1] и выдумка [doc99].'`\n"
                "  - Regex находит `['doc1', 'doc1', 'doc99']` → дедупликация в порядке появления: `valid_citations = ['doc1']`, `hallucinated_citations = ['doc99']`.\n"
                "  - `abstained = False`, `is_grounded = False` (есть фейковый ID `[doc99]`).\n"
                "- **Кейс B (честный отказ):** `answer = \"I don't know based on the provided context.\"`\n"
                "  - `valid_citations = []`, `hallucinated_citations = []`, `abstained = True` → `is_grounded = True`.\n"
                "- **Кейс C (голословный ответ без ссылок):** `answer = 'Лимит 100 RPS.'` → `is_grounded = False`.\n\n"
                "*Для `build_grounded_prompt`:* блоки `f'[{id}] {body}'` склеиваются через `'\\n\\n'` (+2 символа на разделитель), пока помещаются в `max_context_chars`."
            ),
            "official_docs": {
                "title": "Grounded Generation & Attribution Verification",
                "url": "https://ai.google.dev/gemini-api/docs/grounding",
                "signature": "verify_citations(answer, allowed_doc_ids) -> {is_grounded, valid_citations, hallucinated_citations}",
                "ru_explanation": "Детерминированная проверка цитат после генерации не даёт пользователю увидеть выдуманные источники и служит сигналом для fallback/retry.",
            },
            "notebook_prompt": {
                "note_number": "M11-05",
                "title": "Grounded Prompt & Citation Verifier",
                "what_to_draw": "Поток: Top-K Chunks -> Prompt [id] blocks -> LLM Answer -> Regex [id] Extractor -> Diff vs allowed_ids -> [Pass | Block Hallucination].",
                "why_it_matters": "В корпоративном AI (legal, fintech, medical) непроверенная ссылка хуже, чем честный отказ.",
            },
            "interview_trap": {
                "question": "Если модель поставила валидный `[doc1]`, гарантирует ли это 100% правдивость текста перед ссылкой?",
                "ideal_answer": (
                    "Нет! Regex-верификатор проверяет только существование ID источника (отсутствие выдуманных ссылок). "
                    "Семантическую верность (faithfulness) проверяют отдельным LLM-as-a-Judge или NLI-классификатором (тема M12)."
                ),
            },
            "task_markdown": (
                "Реализуйте две функции:\n\n"
                "1. `build_grounded_prompt(query: str, chunks: list[dict], max_context_chars: int = 2000) -> str`:\n"
                "   - Каждый чанк имеет `id` и `content` (или `text`). Формат блока: `f\"[{chunk['id']}] {body}\"`. \n"
                "   - Добавляйте блоки через `'\\n\\n'`, пока длина итогового контекста `<= max_context_chars`.\n"
                "   - Включите инструкцию цитировать источники в формате `[doc_id]` и отвечать `\"I don't know\"` при нехватке данных, сам контекст и вопрос `query`.\n\n"
                "2. `verify_citations(answer: str, allowed_doc_ids: set[str] | list[str]) -> dict`:\n"
                "   - Извлеките все ссылки формата `r'\\[([A-Za-z0-9_.:-]+)\\]'` в порядке появления (без дубликатов).\n"
                "   - Разделите на `valid_citations` (есть в `allowed_doc_ids`) и `hallucinated_citations` (нет в `allowed_doc_ids`).\n"
                "   - `abstained = (\"i don't know\" in answer.lower()) or (\"не знаю\" in answer.lower())`.\n"
                "   - `is_grounded = (len(hallucinated_citations) == 0) and (len(valid_citations) > 0 or abstained)`.\n"
                "   - Верните `{'is_grounded': bool, 'valid_citations': list[str], 'hallucinated_citations': list[str], 'abstained': bool}`."
            ),
            "starter_code": (
                "import re\n"
                "from typing import Iterable\n\n\n"
                "def build_grounded_prompt(\n"
                "    query: str,\n"
                "    chunks: list[dict],\n"
                "    max_context_chars: int = 2000,\n"
                ") -> str:\n"
                "    # Шаг 1: формируйте блоки f'[{c[\"id\"]}] {body}' и добавляйте их, пока сумма длин + разделителей '\\n\\n' <= max_context_chars\n"
                "    # Шаг 2: верните промпт с инструкцией цитировать [doc_id] / говорить \"I don't know\", контекстом и Question: {query}\n"
                "    raise NotImplementedError('Implement build_grounded_prompt')\n\n\n"
                "def verify_citations(answer: str, allowed_doc_ids: Iterable[str]) -> dict:\n"
                "    # Шаг 1: вытащите ссылки r'\\[([A-Za-z0-9_.:-]+)\\]' и дедуплицируйте в порядке появления\n"
                "    # Шаг 2: разложите на valid_citations и hallucinated_citations, проверьте abstained (\"i don't know\" / \"не знаю\")\n"
                "    # Шаг 3: вычислите is_grounded = (not hallucinated) and (bool(valid) or abstained)\n"
                "    raise NotImplementedError('Implement verify_citations')\n"
            ),
            "reference_solution": (
                "import re\n"
                "from typing import Iterable\n\n\n"
                "def build_grounded_prompt(\n"
                "    query: str,\n"
                "    chunks: list[dict],\n"
                "    max_context_chars: int = 2000,\n"
                ") -> str:\n"
                "    blocks: list[str] = []\n"
                "    used_chars = 0\n"
                "    for c in chunks:\n"
                "        body = c.get('content') if 'content' in c else c.get('text', '')\n"
                "        block = f\"[{c['id']}] {body}\"\n"
                "        sep = 2 if blocks else 0\n"
                "        if used_chars + sep + len(block) > max_context_chars:\n"
                "            break\n"
                "        blocks.append(block)\n"
                "        used_chars += sep + len(block)\n\n"
                "    context = '\\n\\n'.join(blocks) if blocks else '(no context provided)'\n"
                "    return (\n"
                "        'Answer the question using ONLY the context below. '\n"
                "        'Cite sources using [doc_id]. If the context is insufficient, say \"I don\\'t know\".\\n\\n'\n"
                "        f'Context:\\n{context}\\n\\n'\n"
                "        f'Question: {query}'\n"
                "    )\n\n\n"
                "def verify_citations(answer: str, allowed_doc_ids: Iterable[str]) -> dict:\n"
                "    allowed = set(allowed_doc_ids)\n"
                "    found = re.findall(r'\\[([A-Za-z0-9_.:-]+)\\]', answer)\n"
                "    valid: list[str] = []\n"
                "    hallucinated: list[str] = []\n"
                "    seen: set[str] = set()\n"
                "    for cid in found:\n"
                "        if cid in seen:\n"
                "            continue\n"
                "        seen.add(cid)\n"
                "        if cid in allowed:\n"
                "            valid.append(cid)\n"
                "        else:\n"
                "            hallucinated.append(cid)\n\n"
                "    lower = answer.lower()\n"
                "    abstained = (\"i don't know\" in lower) or ('не знаю' in lower)\n"
                "    is_grounded = (len(hallucinated) == 0) and (len(valid) > 0 or abstained)\n"
                "    return {\n"
                "        'is_grounded': is_grounded,\n"
                "        'valid_citations': valid,\n"
                "        'hallucinated_citations': hallucinated,\n"
                "        'abstained': abstained,\n"
                "    }\n"
            ),
            "test_code": (
                "from solution import build_grounded_prompt, verify_citations\n\n\n"
                "def test_build_grounded_prompt_respects_budget():\n"
                "    chunks = [\n"
                "        {'id': 'doc1', 'content': 'Short fact.'},\n"
                "        {'id': 'doc2', 'content': 'X' * 500},\n"
                "    ]\n"
                "    prompt = build_grounded_prompt('What?', chunks, max_context_chars=40)\n"
                "    assert '[doc1] Short fact.' in prompt\n"
                "    assert '[doc2]' not in prompt\n"
                "    assert 'Question: What?' in prompt\n\n\n"
                "def test_verify_citations_valid_and_deduplicated():\n"
                "    res = verify_citations('Fact [doc1] confirmed by [doc2] and [doc1].', {'doc1', 'doc2'})\n"
                "    assert res['is_grounded'] is True\n"
                "    assert res['valid_citations'] == ['doc1', 'doc2']\n"
                "    assert res['hallucinated_citations'] == []\n\n\n"
                "def test_verify_citations_catches_hallucination():\n"
                "    res = verify_citations('According to [doc1] and [fake-99].', ['doc1'])\n"
                "    assert res['is_grounded'] is False\n"
                "    assert res['hallucinated_citations'] == ['fake-99']\n\n\n"
                "def test_verify_citations_ungrounded_vs_abstention():\n"
                "    no_cite = verify_citations('The answer is 42.', {'doc1'})\n"
                "    assert no_cite['is_grounded'] is False\n"
                "    abstain = verify_citations(\"I don't know based on the provided context.\", {'doc1'})\n"
                "    assert abstain['is_grounded'] is True\n"
                "    assert abstain['abstained'] is True\n"
            ),
            "sql_setup": None,
            "hints": [
                {"level": 1, "penalty_pct": 15, "title": "Бюджет контекста", "content": "Учитывайте разделитель `'\\n\\n'` (+2 символа), когда проверяете `used_chars + sep + len(block) <= max_context_chars`."},
                {"level": 2, "penalty_pct": 30, "title": "Регулярка для цитат", "content": "`re.findall(r'\\[([A-Za-z0-9_.:-]+)\\]', answer)` вернёт список всех ID внутри квадратных скобок."},
                {"level": 3, "penalty_pct": 50, "title": "Условие grounded", "content": "Ответ считается grounded только если `hallucinated` пуст и при этом есть хотя бы одна валидная цитата ИЛИ явный отказ (`I don't know` / `не знаю`)."},
            ],
        },
        {
            "id": "m11-l6-qdrant-payload-filters-tables",
            "order": 6,
            "title": "Qdrant Payload Pre-Filtering и табличный RAG без потери заголовков",
            "lesson_type": "python",
            "xp": 160,
            "estimated_minutes": 20,
            "difficulty": "advanced",
            "theory_markdown": (
                "### 20/80: Две главные боли корпоративного RAG — Мультитенантность и Таблицы\n\n"
                "В реальном продакшне (финтех, маркетплейсы, внутренние базы знаний) чистый векторный поиск ломается в двух местах:\n\n"
                "1. **Post-Filtering Starvation (почему Qdrant фильтрует ДО top-k):** если сначала взять глобальный `top_k=5` по всей коллекции, а потом отфильтровать по `tenant_id == 'kaspi'` или `year >= 2025`, то клиент с малой долей документов получит **0 результатов** (все 5 слотов займёт крупный тенант!). "
                "В **Qdrant** используется **Payload Pre-Filtering** (Filterable HNSW) с булевыми клаузами `must` (AND), `should` (OR) и `must_not` (NOT) по точному `match` и числовому `range` (`gte`/`lte`) **до** ранжирования векторов.\n"
                "2. **Потеря шапки в таблицах (`chunk_markdown_table`):** обычный текстовый чанкер отрезает первую строку Markdown-таблицы (`| Тариф | Лимит | Цена |`) от 25-й строки (`| Pro | 100 RPS | $49 |`). Без названий колонок строка `Pro | 100 | 49` превращается в бессмысленный набор цифр. "
                "Правильный паттерн — превращать каждую строку таблицы в самодостаточный чанк `'Тариф: Pro | Лимит: 100 RPS | Цена: $49'`."
            ),
            "worked_example_markdown": (
                "**1. Разбор `chunk_markdown_table(md_table, doc_id='pricing')`:**\n"
                "```markdown\n"
                "| Plan | RPS | Price |\n"
                "| :--- | :---: | ---: |\n"
                "| Free | 5 | $0 |\n"
                "| Pro | 100 | $49 |\n"
                "```\n"
                "- Шапка `['Plan', 'RPS', 'Price']`, строка-разделитель `| :--- | :---: | ---: |` валидируется и пропускается.\n"
                "- Строка 0 превращается в самодостаточный чанк:\n"
                "  `{'id': 'pricing#row-0', 'doc_id': 'pricing', 'row_index': 0, 'text': 'Plan: Free | RPS: 5 | Price: $0', 'payload': {'Plan': 'Free', 'RPS': '5', 'Price': '$0'}}`.\n\n"
                "**2. Разбор `qdrant_filtered_search` (Pre-Filtering):**\n"
                "- Запрос: `must=[{'key': 'tenant', 'match': {'value': 'acme'}}, {'key': 'year', 'range': {'gte': 2025, 'lte': 2026}}]`, `must_not=[{'key': 'archived', 'match': {'value': True}}]`, `should=[{'key': 'tier', 'match': {'value': 'gold'}}, {'key': 'tier', 'match': {'value': 'silver'}}]`.\n"
                "- Сначала отсекаются точки чужих тенантов, архивные и старые года, и **только среди прошедших фильтр** считается `cosine_similarity` и берётся `top_k`!"
            ),
            "official_docs": {
                "title": "Qdrant Docs — Payload Filtering Clauses (must / should / must_not)",
                "url": "https://qdrant.tech/documentation/concepts/filtering/",
                "signature": "Filter(must=[FieldCondition(key=..., match=MatchValue(...), range=Range(gte=..., lte=...))])",
                "ru_explanation": "В Qdrant клауза `must` требует выполнения всех условий, `must_not` исключает совпадения, а непустой `should` требует выполнения хотя бы одного условия.",
            },
            "notebook_prompt": {
                "note_number": "M11-06",
                "title": "Qdrant Pre-Filtering & Header-Injected Table Chunks",
                "what_to_draw": "Слева: Таблица -> каждая строка склеена с Header (`Col: Val | Col: Val`). Справа: воронка Qdrant `All Points -> Pre-Filter (must & should & !must_not) -> Cosine Top-K` (и перечёркнутый антипаттерн Post-Filter).",
                "why_it_matters": "Обеспечивает строгую изоляцию данных между клиентами (ACL / Multi-tenancy) без просадки recall и точные ответы по финансовым/тарифным таблицам.",
            },
            "interview_trap": {
                "question": "Почему наивный `Post-Filtering` (сначала ANN Top-10 по всему индексу, потом `WHERE tenant_id = X`) опасен в multi-tenant RAG?",
                "ideal_answer": (
                    "Если у тенанта `X` всего 50 чанков из 1 000 000 в общем индексе, в глобальный Top-10 почти наверняка попадут только документы крупных тенантов. "
                    "После `WHERE tenant_id = X` останется пустой список, хотя релевантные документы у тенанта `X` есть. Нужен Pre-Filtering / Filterable HNSW."
                ),
            },
            "task_markdown": (
                "Реализуйте табличный чанкер и Qdrant-фильтрацию:\n\n"
                "1. `chunk_markdown_table(md_table: str, doc_id: str) -> list[dict]`:\n"
                "   - Если `md_table` пуст или состоит только из пробелов — верните `[]`.\n"
                "   - Соберите непустые строки; каждая строка таблицы разбирается снятием крайних `|` и разбиением по `|` с `.strip()` ячеек.\n"
                "   - Минимум 2 строки: индекс `0` — заголовки колонок (непустой список), индекс `1` — разделитель, где количество ячеек равно числу заголовков и каждая ячейка соответствует `r'^:?-+:?$'` (иначе `ValueError`).\n"
                "   - Для каждой строки данных (начиная с индекса `2`, нумерация `row_index = 0, 1, ...`): если число ячеек `!= len(headers)` — `ValueError`. "
                "Сформируйте `text = ' | '.join(f'{h}: {v}' for h, v in zip(headers, cells))` и верните список словарей:\n"
                "     `{'id': f'{doc_id}#row-{row_index}', 'doc_id': doc_id, 'row_index': row_index, 'text': text, 'payload': dict(zip(headers, cells))}`.\n\n"
                "2. `matches_qdrant_filter(payload: dict, query_filter: dict | None) -> bool`:\n"
                "   - Если `query_filter` пуст или `None` — `True`.\n"
                "   - Поддержите условия двух типов:\n"
                "     - `{'key': k, 'match': {'value': val}}`: точное совпадение `payload[k] == val` (внимание: в Python `True == 1`, поэтому `bool` должен совпадать только с `bool`!).\n"
                "     - `{'key': k, 'range': {'gte': ..., 'lte': ..., 'gt': ..., 'lt': ...}}`: значение `payload.get(k)` должно быть числом (`int`/`float`, но НЕ `bool`) и удовлетворять всем указанным границам.\n"
                "   - Клаузы в `query_filter`: `'must'` (все `True`), `'must_not'` (ни одно не `True`), `'should'` (если список задан и непуст — хотя бы одно `True`).\n\n"
                "3. `qdrant_filtered_search(query_vec: list[float], points: list[dict], query_filter: dict | None = None, top_k: int = 5) -> list[dict]`:\n"
                "   - Проверьте `len(query_vec) > 0` и `top_k >= 1` (иначе `ValueError`).\n"
                "   - **Сначала** отфильтруйте `points` (`{'id': str, 'vector': list[float], 'payload': dict}`) через `matches_qdrant_filter`.\n"
                "   - Для прошедших точек вычислите `score = cosine_similarity(query_vec, pt['vector'])` (при несовпадении размерности векторов — `ValueError`, при нулевой норме — `0.0`).\n"
                "   - Отсортируйте по `(-score, str(pt['id']))` и верните до `top_k` словарей `{'id': pt['id'], 'score': score, 'payload': dict(pt.get('payload') or {})}`."
            ),
            "starter_code": (
                "import math\n"
                "import re\n\n\n"
                "def chunk_markdown_table(md_table: str, doc_id: str) -> list[dict]:\n"
                "    # Шаг 1: если md_table пуст -> []; разбейте непустые строки на ячейки через strip('|').split('|')\n"
                "    # Шаг 2: проверьте наличие шапки и строки-разделителя r'^:?-+:?$' той же ширины (иначе ValueError)\n"
                "    # Шаг 3: превратите каждую строку данных в 'Header: Val | ...' с полями id, doc_id, row_index, text, payload\n"
                "    raise NotImplementedError('Implement chunk_markdown_table')\n\n\n"
                "def matches_qdrant_filter(payload: dict, query_filter: dict | None) -> bool:\n"
                "    # Шаг 1: если query_filter пуст -> True; реализуйте проверку одиночного условия match (без склейки bool и int) и range (gte/lte/gt/lt)\n"
                "    # Шаг 2: проверьте клаузы must (all), must_not (not any) и непустой should (any)\n"
                "    raise NotImplementedError('Implement matches_qdrant_filter')\n\n\n"
                "def qdrant_filtered_search(\n"
                "    query_vec: list[float],\n"
                "    points: list[dict],\n"
                "    query_filter: dict | None = None,\n"
                "    top_k: int = 5,\n"
                ") -> list[dict]:\n"
                "    # Шаг 1: проверьте query_vec и top_k >= 1; выполните PRE-FILTERING точек через matches_qdrant_filter\n"
                "    # Шаг 2: посчитайте cosine similarity для отфильтрованных точек, отсортируйте по (-score, str(id)) и верните [:top_k]\n"
                "    raise NotImplementedError('Implement qdrant_filtered_search')\n"
            ),
            "reference_solution": (
                "import math\n"
                "import re\n\n"
                "_SEP_CELL_RE = re.compile(r'^:?-+:?$')\n\n\n"
                "def _parse_row(line: str) -> list[str]:\n"
                "    s = line.strip()\n"
                "    if s.startswith('|'):\n"
                "        s = s[1:]\n"
                "    if s.endswith('|'):\n"
                "        s = s[:-1]\n"
                "    return [cell.strip() for cell in s.split('|')]\n\n\n"
                "def chunk_markdown_table(md_table: str, doc_id: str) -> list[dict]:\n"
                "    if not md_table or not md_table.strip():\n"
                "        return []\n"
                "    lines = [ln.strip() for ln in md_table.splitlines() if ln.strip()]\n"
                "    if len(lines) < 2:\n"
                "        raise ValueError('Markdown table must contain header and separator rows')\n\n"
                "    headers = _parse_row(lines[0])\n"
                "    sep_cells = _parse_row(lines[1])\n"
                "    if not headers or any(not h for h in headers):\n"
                "        raise ValueError('Table headers must be non-empty')\n"
                "    if len(sep_cells) != len(headers) or not all(_SEP_CELL_RE.match(c) for c in sep_cells):\n"
                "        raise ValueError('Invalid markdown table separator row')\n\n"
                "    chunks: list[dict] = []\n"
                "    for row_idx, raw_line in enumerate(lines[2:]):\n"
                "        cells = _parse_row(raw_line)\n"
                "        if len(cells) != len(headers):\n"
                "            raise ValueError(f'Row {row_idx} column count mismatch')\n"
                "        text = ' | '.join(f'{h}: {v}' for h, v in zip(headers, cells))\n"
                "        chunks.append(\n"
                "            {\n"
                "                'id': f'{doc_id}#row-{row_idx}',\n"
                "                'doc_id': doc_id,\n"
                "                'row_index': row_idx,\n"
                "                'text': text,\n"
                "                'payload': dict(zip(headers, cells)),\n"
                "            }\n"
                "        )\n"
                "    return chunks\n\n\n"
                "def _eval_condition(payload: dict, cond: dict) -> bool:\n"
                "    key = cond.get('key')\n"
                "    if 'match' in cond:\n"
                "        if key not in payload:\n"
                "            return False\n"
                "        actual = payload[key]\n"
                "        expected = cond['match'].get('value')\n"
                "        if isinstance(actual, bool) != isinstance(expected, bool):\n"
                "            return False\n"
                "        return actual == expected\n\n"
                "    if 'range' in cond:\n"
                "        actual = payload.get(key)\n"
                "        if not isinstance(actual, (int, float)) or isinstance(actual, bool):\n"
                "            return False\n"
                "        rng = cond['range']\n"
                "        if 'gte' in rng and actual < rng['gte']:\n"
                "            return False\n"
                "        if 'lte' in rng and actual > rng['lte']:\n"
                "            return False\n"
                "        if 'gt' in rng and actual <= rng['gt']:\n"
                "            return False\n"
                "        if 'lt' in rng and actual >= rng['lt']:\n"
                "            return False\n"
                "        return True\n\n"
                "    raise ValueError(f'Unsupported filter condition: {cond}')\n\n\n"
                "def matches_qdrant_filter(payload: dict, query_filter: dict | None) -> bool:\n"
                "    if not query_filter:\n"
                "        return True\n"
                "    must = query_filter.get('must') or []\n"
                "    if not all(_eval_condition(payload, c) for c in must):\n"
                "        return False\n"
                "    must_not = query_filter.get('must_not') or []\n"
                "    if any(_eval_condition(payload, c) for c in must_not):\n"
                "        return False\n"
                "    should = query_filter.get('should')\n"
                "    if should and not any(_eval_condition(payload, c) for c in should):\n"
                "        return False\n"
                "    return True\n\n\n"
                "def _cosine(a: list[float], b: list[float]) -> float:\n"
                "    if not a or len(a) != len(b):\n"
                "        raise ValueError('Vector dimension mismatch')\n"
                "    na = math.sqrt(sum(x * x for x in a))\n"
                "    nb = math.sqrt(sum(y * y for y in b))\n"
                "    if na == 0.0 or nb == 0.0:\n"
                "        return 0.0\n"
                "    return sum(x * y for x, y in zip(a, b)) / (na * nb)\n\n\n"
                "def qdrant_filtered_search(\n"
                "    query_vec: list[float],\n"
                "    points: list[dict],\n"
                "    query_filter: dict | None = None,\n"
                "    top_k: int = 5,\n"
                ") -> list[dict]:\n"
                "    if not query_vec or top_k < 1:\n"
                "        raise ValueError('query_vec must be non-empty and top_k >= 1')\n"
                "    scored: list[dict] = []\n"
                "    for pt in points:\n"
                "        payload = pt.get('payload') or {}\n"
                "        if not matches_qdrant_filter(payload, query_filter):\n"
                "            continue\n"
                "        score = _cosine(query_vec, pt['vector'])\n"
                "        scored.append({'id': pt['id'], 'score': score, 'payload': dict(payload)})\n"
                "    scored.sort(key=lambda r: (-r['score'], str(r['id'])))\n"
                "    return scored[:top_k]\n"
            ),
            "test_code": (
                "import pytest\n"
                "from solution import chunk_markdown_table, matches_qdrant_filter, qdrant_filtered_search\n\n\n"
                "def test_chunk_markdown_table_injects_headers_into_every_row():\n"
                "    md = (\n"
                "        '| Plan | Max RPS | Monthly Price |\\n'\n"
                "        '| :--- | :---: | ---: |\\n'\n"
                "        '| Starter | 10 | $0 |\\n'\n"
                "        '| Enterprise | 500 | $299 |\\n'\n"
                "    )\n"
                "    chunks = chunk_markdown_table(md, doc_id='tariffs')\n"
                "    assert len(chunks) == 2\n"
                "    assert chunks[0]['id'] == 'tariffs#row-0'\n"
                "    assert chunks[0]['text'] == 'Plan: Starter | Max RPS: 10 | Monthly Price: $0'\n"
                "    assert chunks[1]['text'] == 'Plan: Enterprise | Max RPS: 500 | Monthly Price: $299'\n"
                "    assert chunks[1]['payload'] == {'Plan': 'Enterprise', 'Max RPS': '500', 'Monthly Price': '$299'}\n\n\n"
                "def test_chunk_markdown_table_empty_and_malformed():\n"
                "    assert chunk_markdown_table('   \\n  ', 'd') == []\n"
                "    with pytest.raises(ValueError):\n"
                "        chunk_markdown_table('| A | B |\\n| not-a-sep | val |', 'd')\n"
                "    with pytest.raises(ValueError):\n"
                "        chunk_markdown_table('| A | B |\\n| --- | --- |\\n| only_one_col |', 'd')\n\n\n"
                "def test_qdrant_pre_filtering_prevents_post_filter_starvation():\n"
                "    # 3 exact-match vectors belong to tenant 'other', only 1 slightly lower vector belongs to 'kaspi'\n"
                "    points = [\n"
                "        {'id': 'p1', 'vector': [1.0, 0.0], 'payload': {'tenant': 'other', 'year': 2026, 'tier': 'gold', 'archived': False}},\n"
                "        {'id': 'p2', 'vector': [1.0, 0.0], 'payload': {'tenant': 'other', 'year': 2026, 'tier': 'gold', 'archived': False}},\n"
                "        {'id': 'p3', 'vector': [0.9, 0.4], 'payload': {'tenant': 'kaspi', 'year': 2023, 'tier': 'gold', 'archived': False}},\n"
                "        {'id': 'p4', 'vector': [0.8, 0.6], 'payload': {'tenant': 'kaspi', 'year': 2026, 'tier': 'silver', 'archived': False}},\n"
                "        {'id': 'p5', 'vector': [1.0, 0.0], 'payload': {'tenant': 'kaspi', 'year': 2026, 'tier': 'gold', 'archived': True}},\n"
                "    ]\n"
                "    q_filter = {\n"
                "        'must': [\n"
                "            {'key': 'tenant', 'match': {'value': 'kaspi'}},\n"
                "            {'key': 'year', 'range': {'gte': 2025, 'lte': 2027}},\n"
                "        ],\n"
                "        'should': [\n"
                "            {'key': 'tier', 'match': {'value': 'gold'}},\n"
                "            {'key': 'tier', 'match': {'value': 'silver'}},\n"
                "        ],\n"
                "        'must_not': [\n"
                "            {'key': 'archived', 'match': {'value': True}},\n"
                "        ],\n"
                "    }\n"
                "    res = qdrant_filtered_search([1.0, 0.0], points, query_filter=q_filter, top_k=1)\n"
                "    assert len(res) == 1\n"
                "    assert res[0]['id'] == 'p4'\n"
                "    assert res[0]['score'] == pytest.approx(0.8)\n\n\n"
                "def test_bool_does_not_falsely_match_int_in_filter():\n"
                "    assert matches_qdrant_filter({'count': True}, {'must': [{'key': 'count', 'range': {'gte': 1}}]}) is False\n"
                "    assert matches_qdrant_filter({'flag': 1}, {'must': [{'key': 'flag', 'match': {'value': True}}]}) is False\n"
            ),
            "sql_setup": None,
            "hints": [
                {"level": 1, "penalty_pct": 15, "title": "Разбор строки Markdown-таблицы", "content": "Снимите только один ведущий и один замыкающий символ `|` (не `.strip('|')`, если крайняя ячейка может быть пустой!), затем сделайте `[c.strip() for c in s.split('|')]`."},
                {"level": 2, "penalty_pct": 30, "title": "Ловушка bool и int в Python", "content": "В Python `isinstance(True, int)` равно `True` и `True == 1`! В `range` отсекайте `isinstance(val, bool)`, а в `match` проверяйте `isinstance(actual, bool) == isinstance(expected, bool)`."},
                {"level": 3, "penalty_pct": 50, "title": "Pre-Filtering до Top-K", "content": "Проверяйте `if not matches_qdrant_filter(payload, query_filter): continue` до расчёта косинусной близости и до среза `[:top_k]`."},
            ],
        },
    ],
}
