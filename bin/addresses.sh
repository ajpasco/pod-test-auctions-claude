#!/usr/bin/env bash
# The public addresses of both apps, for the release scripts. https, except in local mode.

missing=()
for setting in APP_HOST API_HOST; do
    if [[ -z ${!setting:-} ]]; then missing+=("$setting"); fi
done
if ((${#missing[@]})); then
    printf "%s: set %s first\n" "$0" "${missing[*]}" >&2
    exit 1
fi
scheme=https
if [[ ${APP_ENV:-} == local ]]; then scheme=http; fi
# shellcheck disable=SC2034 # Used by the scripts that load this file.
app_url=$scheme://$APP_HOST api_url=$scheme://$API_HOST
