# Day 6 grounded explanations

Retrieval decides which songs appear and in what order. Explanation happens
afterward, so it cannot change the scores or replace a track.

**Grounding** means giving a model evidence for its answer. Sonar sends a
listener's query and catalog metadata to a local language model. It asks for
a sentence, the genre and the tags used as evidence. The model never hears
the song.

**Validation** checks that the answer is structured JSON, the cited genre
matches exactly and every cited tag belongs to the track. A made-up tag
invalidates the response. These checks cannot prove every claim in the prose.
Treat explanations as suggestions and inspect their citations.

**Untrusted input** includes the query, title and tags. Sonar serializes them
as JSON in a user message and keeps instructions in the system message.
This reduces the risk of an input being treated as a command.

**Fallbacks** keep search useful when inference fails. Sonar describes the
available genre and tags directly. With neither field available, it says
there is insufficient information.

**Caching** saves validated answers under a hash of the request and model
identity. Timeouts and limited retries handle temporary failures. A sliding
window limits expensive requests while leaving ordinary search available.
