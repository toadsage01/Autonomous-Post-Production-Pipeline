# reaction-trim

MCP server + skill over `builds/editor-agent`. Before enabling, set `EDITOR_AGENT_HOME`
to the absolute path of `builds/editor-agent` in a checkout whose root `.venv` is installed
(`.claude/hooks/session-start.sh` builds it).

Install: `/plugin marketplace add <path-to-checkout>/builds/editor-agent/marketplace`,
then `/plugin install reaction-trim@praper-post-production`.
