#!/usr/bin/env bash
# Loaded by the scripts that are for a developer's computer only. With APP_ENV=local the shell's
# settings are kept. With no settings at all, the made-up ones are used. Anything else could be
# production, so the script stops.

if [[ ${APP_ENV:-} != local ]]; then
    while IFS= read -r setting; do
        setting=${setting%=}
        if [[ -n ${!setting:-} ]]; then
            printf "%s runs only on a developer's computer. %s is set and APP_ENV is not \"local\".\n" \
                "$0" "$setting" >&2
            exit 1
        fi
    done < <(grep -E '^[A-Z0-9_]+=' .env.example)
    export POD_DATABASE=${POD_DATABASE:-lotline_dev} POD_PORT=${POD_PORT:-3000}
    # shellcheck source=checks/env.sh
    . checks/env.sh
fi
