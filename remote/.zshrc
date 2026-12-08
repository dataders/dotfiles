#
# Executes commands at the start of an interactive session.
#

# Source Prezto
if [[ -s "${ZDOTDIR:-$HOME}/.zprezto/init.zsh" ]]; then
  source "${ZDOTDIR:-$HOME}/.zprezto/init.zsh"
fi

# PATH
[[ -d "$HOME/.local/bin" ]] && export PATH="$HOME/.local/bin:$PATH"
[[ -d "$HOME/.cargo/bin" ]] && export PATH="$HOME/.cargo/bin:$PATH"
[[ -d "$HOME/.npm-global/bin" ]] && export PATH="$HOME/.npm-global/bin:$PATH"

# Browser-based OAuth (databricks auth login, gh auth login, gcloud auth
# login, ...) forwards to url-open-relay on the Mac — see
# ~/.local/bin/xdg-open (repo:remote/bin/xdg-open) and the reverse tunnel
export BROWSER="$HOME/.local/bin/xdg-open"

# Headless boxes have no D-Bus secret service, so `databricks auth login`
# can't reach an OS keyring — fall back to storing the OAuth token in
# ~/.databrickscfg (already private, symlinked through dotfiles_env)
export DATABRICKS_AUTH_STORAGE=plaintext

# Completions
autoload -U +X bashcompinit && bashcompinit

# Aliases
alias gh='nocorrect gh'

# Modern CLI tools
alias cat='bat --paging=never'
alias ls='eza --icons --group-directories-first'
alias ll='eza -la --icons --group-directories-first --git'
alias tree='eza --tree --icons'

# Private/local overlays from dotfiles_env (not committed to public dotfiles repo)
for f in \
  "$HOME/Developer/dotfiles_env/secrets.zsh" \
  "$HOME/Developer/dotfiles_env/local.zsh"; do
  [[ -f "$f" ]] && source "$f"
done

# Starship prompt
eval "$(starship init zsh)"

# Zoxide (smarter cd)
eval "$(zoxide init zsh)"

# direnv (per-repo .envrc -> source_dotfiles_env overlays)
command -v direnv >/dev/null && eval "$(direnv hook zsh)"

# fzf (--zsh requires 0.48+; fall back to key-bindings/completion scripts)
if fzf --zsh &>/dev/null; then
  source <(fzf --zsh)
elif [[ -f /usr/share/doc/fzf/examples/key-bindings.zsh ]]; then
  source /usr/share/doc/fzf/examples/key-bindings.zsh
  [[ -f /usr/share/doc/fzf/examples/completion.zsh ]] && source /usr/share/doc/fzf/examples/completion.zsh
fi

# forgit (fzf-powered git commands) — git-cloned here since there's no writable
# Homebrew Cellar on this box (see remote/setup.sh)
[[ -f "$HOME/.local/share/zsh-plugins/forgit/forgit.plugin.zsh" ]] && \
  source "$HOME/.local/share/zsh-plugins/forgit/forgit.plugin.zsh"

# fzf-tab (same git-clone reasoning as forgit above)
[[ -f "$HOME/.local/share/zsh-plugins/fzf-tab/fzf-tab.plugin.zsh" ]] && \
  source "$HOME/.local/share/zsh-plugins/fzf-tab/fzf-tab.plugin.zsh"
# fzf-tab zstyle config — shared with .zshrc via .config/zsh/fzf-tab.zsh
# (edit that file, not here, so both stay in sync)
[[ -f "$HOME/Developer/dotfiles/.config/zsh/fzf-tab.zsh" ]] && \
  source "$HOME/Developer/dotfiles/.config/zsh/fzf-tab.zsh"

# fast-syntax-highlighting — must be sourced last so it can wrap all ZLE widgets
# (same git-clone reasoning as forgit above)
[[ -f "$HOME/.local/share/zsh-plugins/fast-syntax-highlighting/F-Sy-H.plugin.zsh" ]] && \
  source "$HOME/.local/share/zsh-plugins/fast-syntax-highlighting/F-Sy-H.plugin.zsh"
alias source='noglob source'


# Claude Code on Bedrock + Mantle (auth: AWS_BEARER_TOKEN_BEDROCK from secrets.zsh).
# Scoped to this alias so plain `claude` keeps the claude.ai login.
claude-bedrock() {
  env \
    -u AWS_ACCESS_KEY_ID \
    -u AWS_SECRET_ACCESS_KEY \
    -u AWS_SESSION_TOKEN \
    CLAUDE_CODE_USE_BEDROCK=1 \
    CLAUDE_CODE_USE_MANTLE=1 \
    AWS_REGION=us-east-1 \
    ANTHROPIC_DEFAULT_OPUS_MODEL=us.anthropic.claude-opus-5-5 \
    claude --dangerously-skip-permissions "$@"
}
