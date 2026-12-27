# Day 5 retrieval evaluation

A **baseline** measures how the current system performs before we try to
improve it. Use the same queries, labels and catalog for later comparisons.

A **judgment** says which tracks are relevant to a request. For synthetic
queries we know the track that inspired each request. We do not know every
other song a listener might enjoy.

**Recall@10** asks what fraction of relevant tracks appear in the first ten.
With one positive per query this is the fraction of queries with a top-ten hit.

**Mean reciprocal rank** rewards finding a relevant track early. If the first
match is third, the query earns 1/3. A miss earns zero. Sonar checks up to
100 returned results, then averages over all queries.

**nDCG@10** rewards every relevant result in the top ten and discounts later
ranks by 1 / log2(rank + 1). Dividing by the score of a perfect ordering puts
the result on a zero-to-one scale.

For one relevant song at rank two, Recall@10 is 1, reciprocal rank is 0.5
and nDCG@10 is about 0.631.

**Bias** matters. Requiring descriptive tags favors richer records. Banning
copied words makes literal matching harder. A listener could enjoy a result
that receives zero credit. Human judgments help check these limitations.
Never choose model settings based on held-out scores.
