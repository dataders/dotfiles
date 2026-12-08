-- Scope Claude Code auto-resume to repos under ~/Developer on Rex builds
-- that expose rex.set (newer than 0.1.0-preview.22).
if type(rex.set) == "function" then
  rex.set("resume.trust.claude.dir", "~/Developer")
end
