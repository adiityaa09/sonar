# Day 7 components and integration

React keeps the current query, search mode and explanation preference in
state. The screen has four states. It starts with suggestions, shows progress
during a request, then displays a result list or a retry message. A successful
search with zero hits offers suggestions for changing the query.

TypeScript defines which fields the interface expects. A track can have a
missing album, an empty tag list or an optional explanation. The display
distinguishes a model response from a catalog fallback. Track artwork is a
decorative pattern derived from the source ID.

The browser sends a GET request to FastAPI using URLSearchParams. Canceling
a request stops the browser waiting. The backend may still finish the work.
React renders returned strings as plain text.

The frontend and backend use different local ports, so they have different
origins. CORS lets the browser read responses from the API when Sonar is
opened on the configured development origin. CORS does not authenticate users.

Continuous integration runs on GitHub pushes and pull requests. One job
checks Python formatting, lint and offline tests. A separate job installs
the locked JavaScript dependencies, checks types and builds the frontend.
Database and model checks run locally.
