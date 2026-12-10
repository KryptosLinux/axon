// Copyright 2026 The Krypton Authors.
// Licensed under the Apache License, Version 2.0 (see LICENSE or
// http://www.apache.org/licenses/LICENSE-2.0).
// PAM owns both credential verification and the lifetime of the session.

module greeter_auth

// sh-safe single-quoting: 'it'\''s'
func shellQuote(s) {
    let out = "'"
    let i = 0
    while i < len(s) {
        let c = s[i]
        if c == "'" { out = out + "'\\''" }
        else { out = out + c }
        i = i + 1
    }
    out = out + "'"
    emit out
}

func authSession(user, password, mode, sessionExec, desktopName) {
    let env = ""
    if len(password) > 0 {
        exec("umask 077; mkdir -p /run/axon; printf '%s' " + shellQuote(password) + " > /run/axon/password")
        env = "AXON_PASSWORD=" + shellQuote(password) + " "
    }
    let base = "exec /usr/bin/env " + env + "/usr/bin/python3 -I /usr/local/libexec/axon-pam " + shellQuote(user) + " " + shellQuote(mode)
    if len(sessionExec) > 0 {
        if len(desktopName) > 0 {
            emit toInt(shellRun(base + " " + shellQuote(sessionExec) + " " + shellQuote(desktopName) + " 2>/tmp/axon-auth.err"))
        }
        emit toInt(shellRun(base + " " + shellQuote(sessionExec) + " 2>/tmp/axon-auth.err"))
    }
    emit toInt(shellRun(base + " 2>/tmp/axon-auth.err"))
}
