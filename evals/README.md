# Manual judgments

Copy queries_manual.template.jsonl to queries_manual.jsonl in this directory.
The empty row is a placeholder. Replace it with about 30 of your own distinct
natural-language requests, one JSON object per line. Save as UTF-8.

- Write each query before looking at results from the systems being compared.
- For relevant_source_ids, enter a nonempty JSON array of distinct integer FMA
  source IDs from test tracks you independently judge relevant. Use source_id,
  not the internal database id. Include multiple matches when justified.
- Use the same catalog and judgments for every method. Do not choose positives
  from one system's top results alone. Keep uncertain queries aside.
- Keep this file local. Do not tune models or prompts on these judgments.
  The runner rejects blank labels and IDs outside the held-out catalog.

