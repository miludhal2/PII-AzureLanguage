## Architecture notes
- Organize code by responsibility so shared concerns stay separate from feature-specific logic.
- Keep domain logic isolated from delivery mechanisms such as CLI, web, or background jobs.
- Prefer explicit module boundaries and stable public entry points.
- Add new folders only when they clarify ownership or reduce coupling.
