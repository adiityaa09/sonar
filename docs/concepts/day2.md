# Day 2 concepts

**ETL** means extract, transform and load. Pandas reads the CSV into a table
called a DataFrame. FMA uses two levels of column labels, so track title and
album title can share the word title without getting mixed up.

**Cleaning** turns inconsistent metadata into usable features. A tag field
looks like a Python list but arrives as text. We parse literals and check
the resulting types. Missing tags become an empty list.

**Data leakage** can make a model look better than it is. If duplicate songs
reach both training and evaluation, the model can see a test example during
training. We deduplicate before assigning splits. Title and artist are a
practical approximation of identity.

**Deterministic splitting** uses a stable hash of each track ID. One of five
hash buckets becomes the evaluation set. Shuffling the input leaves each
ID in the same bucket.

**Idempotency** means importing the same file twice leaves the same catalog
rows. PostgreSQL checks a unique source ID and skips conflicts. Batches keep
each database request manageable. One transaction lets the database roll
back the entire import if a batch fails.

**Tag coverage** measures the share of tracks with at least one usable tag.
Low coverage means future search documents will rely more on other fields.
