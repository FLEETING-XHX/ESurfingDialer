# Match the core's first-line password handling, including CRLF files.
password_is_set() {
	local line='' cr LC_ALL=C
	cr=$(printf '\r')
	if [ ! -r "$1" ]; then return 1; fi
	IFS= read -r line < "$1" || [ -n "$line" ] || return 1
	line=${line%"$cr"}
	[ -n "$line" ] && [ "${#line}" -le 4096 ]
}
