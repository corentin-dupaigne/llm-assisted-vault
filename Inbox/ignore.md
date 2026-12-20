# Threat model, step 3: threats

**TLP:AMBER.** Part of the audit dossier. Not committed: handed over to the teaching staff and the group only inside the encrypted archive of #55.

## Overview

- Project: ios-peer-to-peer
- Version: 0.1, step 3 of 5 (#140)
- Based on: `main` at `b112a533539a8e10a52bf6d48f9b7ec317ed4116` (2026-12-05), as steps 1 and 2
- Last updated: 2026-12-06
- Model: `threat-model.json`, Level 1 diagram; each threat is attached to every element it affects, status Open

IDs follow the [MDN threat modeling guide](https://developer.mozilla.org/en-US/docs/Web/Security/Threat_modeling): T threats. Elements are those of `dataflow.md` (C components, F data flows, S stakeholders) and assets those of `requirements.md` (A). This step only names threats: responses (R) and the requirements that answer them are step 4 (#141), so a threat is listed even when the answer looks obvious.

## Method

STRIDE per element over the Level 1 diagram. Each kind of element is checked against the categories that apply to it:

| Element                | Categories                                                                                  |
| ---------------------- | ------------------------------------------------------------------------------------------- |
| External entity (S)    | Spoofing, Repudiation                                                                       |
| Process (C1 to C8)     | All six                                                                                     |
| Data store (C9 to C14) | Tampering, Information disclosure, Denial of service (no store is a log, so no Repudiation) |
| Data flow (F)          | Tampering, Information disclosure, Denial of service                                        |

Severity is a first estimate from the assets at stake, for ordering the work of step 4: **High** for impersonation or loss of A1, A2 or A5; **Medium** for a limited or indirect effect; **Low** when it needs a trusted dependency to fail or harms availability only.

## Identified threats


### Key custody and identity

| ID | Threat | Category | Affected elements | Assets | Severity | Description |
|----|--------|----------|-------------------|--------|----------|-------------|
| T1 | Any code in the app signs as the user | Spoofing | C6, F3, C1 | A1 | High | The plugin signs any 32-byte digest it is given over F3, without the user being present. Any code running in the app process can obtain signatures for registry AUTH, blobs, handshakes and messages. |
| T2 | Someone holding the unlocked device signs as the user | Spoofing | S1, C7, F2⇄ | A1 | High | The signing key carries no biometric constraint, so whoever uses the unlocked phone uses the identity. |
| T3 | Agreement private key exposed | Information disclosure | C9, F5⇄, F3, C6, C1, C3, C5 | A2, A5, A8 | High | The agreement key is a software key: stored in the Keychain and passed over F3 into Dart memory, where C3 opens blobs and C5 will unwrap message keys. Whoever reads it opens every address blob and every message key ever sent to the user. |
| T4 | Keychain items replaced or deleted | Tampering | C9, F5⇄ | A1, A2, A3 | Medium | Replacing the wrapped key blob, the agreement key or the baseline makes the app load another identity, or hides that the identity changed. |
| T5 | Software identity reachable instead of the enclave key | Elevation of privilege | C1, C3 | A1 | High | The client package exports Identity with generate, fromSeeds and fromJson, and toJson writes both private scalars in the clear. A software identity holds a signing key the process can read: a downgrade from the enclave. At the commit analysed the app builds only an enclave-backed identity and refuses to start without secure hardware, and it has no runtime switch; but nothing restricts the public API to debug builds, so any code in the process can construct and use one (#33). |
| T6 | Platform channel accepts any caller | Elevation of privilege | C6, F3 | A1, A3 | Medium | The method channel checks no caller, so any Dart code in the engine, including a third-party plugin, can call deleteIdentity or createOrLoad with the plugin's privileges. |
| T7 | No record of what the key signed | Repudiation | C6, C7, C1, S1 | A1 | Medium | Nothing records which digests were signed or why. If the key was misused, the user cannot show they did not sign, while contacts hold valid signatures. |
| T8 | Enclave or iOS flaw lets other code use or extract the key | Elevation of privilege | C7 | A1 | Low | A flaw in the Secure Enclave or iOS breaks the assumption that only the app can use the key and that it never leaves the hardware (AS1). |
| T9 | Signing key unavailable | Denial of service | C6, C7, C9, F2⇄, F4⇄, F5⇄ | A1 | Low | Keychain items are unreadable while the device is locked, enclave calls can fail, and Face ID can lock out once the key requires it. The app then cannot sign. |
| T10 | Face ID spoofed or coerced | Spoofing | F2⇄, S1 | A1 | Low | A biometric is spoofed, or the user is forced to look at the phone. Matching is done by iOS (E1). |

### Identity key lifecycle

| ID | Threat | Category | Affected elements | Assets | Severity | Description |
|----|--------|----------|-------------------|--------|----------|-------------|
| T11 | Lost device: the identity cannot be revoked | Spoofing | S1, C7 | A1 | High | Whoever finds or steals the phone and has its passcode speaks as the user. The key cannot be revoked and contacts cannot be told. |
| T12 | Lost device: the identity is gone | Denial of service | C7, C9 | A1, A4 | Medium | A lost device, a restore to another device or an invalidated key loses the identity for good; every contact has to rescan. |
| T13 | Rotated key looks like a substitution | Spoofing | C10, C1, S2 | A4 | Medium | A legitimate new key (reinstall, new device) raises the same key-changed alert as an attacker's substitution. Contacts who learn to accept it accept substitutions too. |
| T14 | Retired identity stays trusted | Spoofing | C10, S2 | A1, A4 | Medium | A deleted identity stays in contacts' lists. Whoever later obtains the old key can still speak as it to them. |

### Contact exchange

| ID | Threat | Category | Affected elements | Assets | Severity | Description |
|----|--------|----------|-------------------|--------|----------|-------------|
| T15 | Card of the wrong person scanned | Spoofing | S2, F6⇄, C2 | A4 | High | An attacker presents their own QR as someone else's. Nothing in a card binds it to a name, so every later check passes for the attacker. |
| T16 | Displayed QR altered between screen and camera | Tampering | F6⇄, C2 | A4 | Medium | An overlay, a relayed screenshot or a compromised display shows another card than the contact's own. |
| T17 | Crafted QR payload | Tampering | C2, F7, C1 | A4 | Medium | A payload with a wrong length, a non-canonical encoding or a point off the curve reaches card decoding, or an invalid key reaches key agreement. |
| T18 | Contact keys altered in storage | Tampering | C10, F9, F23, F24 | A4 | High | Code in the process, an edited file or a restored backup replaces a known contact's keys without any alert. |
| T19 | Contact list reveals who the user talks to | Information disclosure | C10, F9 | A4 | Low | The device, a backup or the screen shows the user's contacts. |
| T20 | Contact store lost or corrupted | Denial of service | C10, F9 | A4 | Low | Contacts are unusable until everyone rescans. |
| T21 | UI lets a substitution or gap through | Spoofing | C1, F1⇄, F22 | A4, A5 | Medium | A key-changed, gap or counter reset alert is unclear or easy to dismiss, or the user compares only the short displayed fingerprint. |

### Registry

| ID | Threat | Category | Affected elements | Assets | Severity | Description |
|----|--------|----------|-------------------|--------|----------|-------------|
| T22 | Registry impersonated | Spoofing | C8, F12⇄, C3 | A8, A10 | Medium | A server accepted by the client because of a wrong pin, a stolen server.key or an operator mistake sees who connects and can withhold or replay blobs. |
| T23 | Client claims another id at the registry | Spoofing | C8, F12⇄, F13⇄ | A1, A8 | High | A client presents another peer's public keys in HELLO and replays a captured AUTH, reuses a nonce, or signs a nonce from another connection, to publish or fetch as that id. |
| T24 | Pinned fingerprint wrong in the build | Tampering | C14, F17⇄, F11 | A10 | Medium | The fingerprint is changed in the source, in CI, or by a mistaken operator message, so clients trust another server. |
| T25 | Pin out of date | Denial of service | C14, F11, F17⇄ | A10, A11 | Medium | The certificate is regenerated without a new build; every client refuses the registry. |
| T26 | TLS key or certificate replaced on the host | Tampering | C13, F15, F16⇄ | A9 | Medium | A replaced key stops every client at pinning, or impersonates the registry if the pin was changed too. |
| T27 | Registry private key read | Information disclosure | C13, F15, F16⇄ | A9 | Medium | server.key is read on the host, or wherever it was generated and copied from. |
| T28 | Address blob forged, swapped or replayed | Tampering | C12, F12⇄, F13⇄, F14, C3, C8 | A8 | Medium | The registry, or anyone who controls it, serves a blob from another author, an older blob still within its validity, or one addressed to someone else. |
| T29 | Registry learns metadata | Information disclosure | C8, C12, F12⇄, F13⇄, F14 | A8 | Medium | The registry sees source IP addresses, which ids publish to which, and when peers are online. |
| T30 | Registry exhausted | Denial of service | C8, C12, F12⇄, F13⇄, F14 | A11 | Medium | Connection floods, authenticated connections left idle, or many free ids each filling 64 blobs exhaust the server. The per-source and idle limits of the spec are not implemented. |
| T31 | Bug reachable before authentication in the registry | Elevation of privilege | C8, F12⇄, F13⇄ | A8, A9, A11 | Medium | The line parser, base64 and point decoding and the authentication gate run for any client; a bug there crashes the server, bypasses the gate or runs code. |
| T32 | Registry abuse cannot be traced | Repudiation | C8 | A11 | Low | The registry keeps no log, so a flood or a replay cannot be tied to an id or an address afterwards. |
| T33 | Malicious replies stall the client | Denial of service | C3, F12⇄ | A11 | Low | A broken or hostile registry sends oversized, malformed or no replies. |

### Peer transport and messages

| ID | Threat | Category | Affected elements | Assets | Severity | Description |
|----|--------|----------|-------------------|--------|----------|-------------|
| T34 | Peer impersonated in the session handshake | Spoofing | C4, F19⇄, S2 | A1, A7 | High | Someone dials as a contact or answers as one: a replayed step 1, a relayed handshake, a man in the middle on the unpinned TLS, or an id looked up but not checked against the card. |
| T35 | Frames altered, reordered or replayed in transit | Tampering | F19⇄, C4 | A5, A7 | High | A party on the network, or one terminating the unauthenticated TLS, edits, reorders, replays or drops frames. |
| T36 | Peer traffic observed | Information disclosure | F19⇄ | A5 | Medium | The peer TLS is unauthenticated; frame sizes, timing and the unsealed keepalive show activity and presence. |
| T37 | Contacts learn the user's address and online times | Information disclosure | S2, F19⇄, F12⇄ | A8 | Medium | A direct connection gives each contact the user's IP address and when they are online. |
| T38 | Listener flooded | Denial of service | C4, F19⇄ | A5 | Medium | Connections, slow handshakes or maximum-size frames before authentication keep contacts from connecting. |
| T39 | Bug reachable before authentication on the device | Elevation of privilege | C4, C5, F19⇄, F20 | A1, A2, A5 | High | Frame, handshake and message decoding run for any host that reaches the listener; a bug there runs in the app with access to everything it holds. |
| T40 | Session secrets leaked | Information disclosure | C4 | A5, A7 | Medium | Ephemeral or derived keys are not wiped, or a counter bug reuses a GCM nonce. |
| T41 | Message replayed into another conversation or under another author | Spoofing | C5, F20 | A5 | Medium | A contact presents a message it received elsewhere as part of this conversation or as written by someone else. |
| T42 | Messages or acks altered, reordered, duplicated or withheld | Tampering | C5, F20, S2 | A5 | High | A contact, or code between C4 and C5, changes, reorders, repeats or drops messages and acks, including the last message of a stream. |
| T43 | Counter reset used to rewrite history | Tampering | C5 | A5 | Medium | A contact, or whoever holds its key, restarts its sequence claiming a lost store, to replace what it said before. |
| T44 | Sending or receipt denied | Repudiation | C5, S2 | A5 | Medium | A contact denies having sent a message, or withholds acks to deny receiving one. |
| T45 | Message store read | Information disclosure | C11, F21 | A5, A6 | High | Messages are read from an unlocked or compromised device, from a backup, or because the store encryption is weak or missing. |
| T46 | Message store altered | Tampering | C11, F21 | A5 | Medium | Messages are inserted or removed, or counters reset, by code in the process or by editing the files. |
| T47 | Message store or outbox grows without bound | Denial of service | C11, C5, F21 | A5 | Low | Messages within the size limits, or an outbox never acked, fill the device. |
| T48 | Message text leaks through the UI | Information disclosure | C1, F1⇄, F22 | A5 | Medium | The app switcher snapshot, notifications, logs or screenshots show messages. |

### Inside the app process

| ID | Threat | Category | Affected elements | Assets | Severity | Description |
|----|--------|----------|-------------------|--------|----------|-------------|
| T49 | Code in the process alters in-process data | Tampering | C1–C6; F3, F7, F8, F10, F18, F20, F22, F23, F24 | A1, A4, A5, A8 | High | A malicious or vulnerable dependency, or injected code, changes what passes between components in the sandbox: digests to sign, cards, addresses, payloads. |
| T50 | Code in the process reads in-process data | Information disclosure | C1, C3, C4, C5, C6, F3, F10, F18, F20, F22 | A2, A5, A8 | High | The same code reads the agreement key, messages and addresses as they pass between components. |
| T51 | Crafted input crashes the app | Denial of service | C1, C2, F7 | A4, A5 | Low | A QR payload, a frame or a stored record that crashes decoding makes the app unusable, possibly at every start. |

### Registry

| ID | Threat | Category | Affected elements | Assets | Severity | Description |
|----|--------|----------|-------------------|--------|----------|-------------|
| T52 | Someone poses as the operator | Spoofing | S3, F16⇄, F17⇄ | A9, A10 | Medium | A message that seems to come from the operator hands the group a wrong certificate or fingerprint. |

## Coverage

Every element of Level 1 against the categories that apply to its kind. A cell holds the threats found, `·` when the category does not apply to that kind, and a note number when the category was checked and no threat found; the notes say why.

Flows that cross a trust boundary come first, since that is where an attacker enters; they are marked ⇄.

| Element | S | T | R | I | D | E |
|---------|---|---|---|---|---|---|
| F1 UI ⇄ | · | (1) | · | T48 | (2) | · |
| F2 Face ID ⇄ | · | (3) | · | (4) | T9 | · |
| F4 Create / sign ⇄ | · | (5) | · | (6) | T9 | · |
| F5 Key items ⇄ | · | T4 | · | T3 | T9 | · |
| F6 QR cards ⇄ | · | T16 | · | (7) | (8) | · |
| F12 Registry protocol ⇄ | · | T28 | · | T29, T37 | T30, T33 | · |
| F13 Contact's registry session ⇄ | · | T28 | · | T29 | T30 | · |
| F16 Provision cert ⇄ | · | T26 | · | T27 | (9) | · |
| F17 Fingerprint ⇄ | · | T24 | · | (10) | T25 | · |
| F19 Peer connection ⇄ | · | T35 | · | T36, T37 | T38 | · |
| S1 User | T2, T10, T11 | · | T7 | · | · | · |
| S2 Contact's device | T13, T14, T15, T34 | · | T44 | · | · | · |
| S3 Registry operator | T52 | · | (11) | · | · | · |
| C1 App | T1, T13, T21 | T17, T49 | T7 | T3, T48, T50 | T51 | T5 |
| C2 QR exchange | T15 | T16, T17, T49 | (12) | (13) | T51 | (14) |
| C3 Registry client | T22 | T28, T49 | (15) | T3, T50 | T33 | T5 |
| C4 Peer transport | T34 | T35, T49 | (16) | T40, T50 | T38 | T39 |
| C5 Message layer | T41 | T42, T43, T49 | T44 | T3, T50 | T47 | T39 |
| C6 Enclave plugin | T1 | T49 | T7 | T3, T50 | T9 | T6 |
| C7 Secure Enclave | T2, T11 | (17) | T7 | (18) | T9, T12 | T8 |
| C8 Registry server | T22, T23 | T28 | T32 | T29 | T30 | T31 |
| C9 Keychain | · | T4 | · | T3 | T9, T12 | · |
| C10 Contact cards | · | T18 | · | T19 | T20 | · |
| C11 Message store | · | T46 | · | T45 | T47 | · |
| C12 Blob table | · | T28 | · | T29 | T30 | · |
| C13 TLS key | · | T26 | · | T27 | (19) | · |
| C14 Pinned fingerprint | · | T24 | · | (20) | T25 | · |
| F3 Identity calls | · | T49 | · | T3, T50 | (21) | · |
| F7 Scanned card | · | T17, T49 | · | (22) | T51 | · |
| F8 Own card | · | T49 | · | (23) | (24) | · |
| F9 Contacts | · | T18 | · | T19 | T20 | · |
| F10 Publish / fetch | · | T49 | · | T50 | (25) | · |
| F11 Pin | · | T24 | · | (26) | T25 | · |
| F14 Sealed blobs | · | T28 | · | T29 | T30 | · |
| F15 Cert & key | · | T26 | · | T27 | (27) | · |
| F18 Peer addresses | · | T49 | · | T50 | (28) | · |
| F20 Payloads | · | T42, T49 | · | T50 | (29) | · |
| F21 Messages | · | T46 | · | T45 | T47 | · |
| F22 Conversations | · | T49 | · | T48, T50 | (30) | · |
| F23 Signing keys | · | T18, T49 | · | (31) | (32) | · |
| F24 Contact keys | · | T18, T49 | · | (33) | (34) | · |

Notes, for the categories checked with no threat:

1. F1 Tampering: Touch input is the user's own; someone else at the screen is the unlocked device spoofing.
2. F1 Denial of service: Local input; nothing to exhaust.
3. F2 Tampering: Biometric matching is done by iOS (E1); spoofing it is covered.
4. F2 Information disclosure: Biometric data never reaches the app (E1).
5. F4 Tampering: Inside iOS between the process and the enclave (E1, AS1).
6. F4 Information disclosure: Carries a digest and a signature, both public once used.
7. F6 Information disclosure: Cards are public by design; only people present see who scans whom.
8. F6 Denial of service: The user scans again.
9. F16 Denial of service: One-off and out of band.
10. F17 Information disclosure: The fingerprint is public by design.
11. S3 Repudiation: The operator is a group member, and a certificate change is visible to everyone because clients stop connecting (see Pin out of date).
12. C2 Repudiation: Scanning is a local action the user starts; there is nothing to deny.
13. C2 Information disclosure: C2 handles public keys only; a card is public by design.
14. C2 Elevation of privilege: Decoding runs in memory-safe Dart; a crash and a bad key are covered as denial of service and tampering.
15. C3 Repudiation: Every registry action is authenticated with the signing key; any record would be the registry's.
16. C4 Repudiation: Frames carry no authorship; who wrote a message is C5's signature.
17. C7 Tampering: The key cannot be modified, only replaced, which is tampering with the Keychain or a lost identity.
18. C7 Information disclosure: The private key never leaves the enclave by design (AS1); a flaw that breaks this is the enclave elevation of privilege.
19. C13 Denial of service: The key is loaded once at start; a missing or replaced key is tampering with it.
20. C14 Information disclosure: The fingerprint is public by design.
21. F3 Denial of service: Both ends in the same process; the plugin or enclave failing is the signing key unavailable.
22. F7 Information disclosure: A scanned card is public by design.
23. F8 Information disclosure: The user's own card is public by design.
24. F8 Denial of service: Both ends in the same process; covered by crafted input crashing the app.
25. F10 Denial of service: Both ends in the same process.
26. F11 Information disclosure: The fingerprint is public by design.
27. F15 Denial of service: Read once at start; a failure is tampering with the key.
28. F18 Denial of service: Both ends in the same process.
29. F20 Denial of service: Both ends in the same process; the listener flood is upstream.
30. F22 Denial of service: Both ends in the same process.
31. F23 Information disclosure: Contact public keys, public by design.
32. F23 Denial of service: Both ends in the same process.
33. F24 Information disclosure: Contact public keys, public by design.
34. F24 Denial of service: Both ends in the same process.

## Required by #140

| Requirement of the issue                                                                                | Threats           |
| ------------------------------------------------------------------------------------------------------- | ----------------- |
| Spoofing of an identity                                                                                 | T1, T11, T23, T34 |
| Tampering with messages, acks and address blobs                                                         | T28, T35, T42     |
| Elevation of privilege through the software identity fallback, and whether it can be reached at runtime | T5                |
| Identity key lifecycle: a lost device                                                                   | T11, T12          |
| Identity key lifecycle: a rotated key                                                                   | T13               |
| Identity key lifecycle: a retired identity                                                              | T14               |
