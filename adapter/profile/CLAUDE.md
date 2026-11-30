`profile.ttl` is the descriptor; every other `.ttl` or `.py`
under this directory is a requirement `rocrate-validator` discovers and runs, and a
module a check imports is named with a leading underscore, which is what keeps it
out.

A requirement here is about what a Bridge does not refuse when it runs the adapter's tests, so a file a Bridge reads to run them is read there and not here.
