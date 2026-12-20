[research.cs.wisc.edu/mist/SoftwareSecurityCourse/Chapters/06-MicrosoftSDL-ThreatModeling.pdf](https://research.cs.wisc.edu/mist/SoftwareSecurityCourse/Chapters/06-MicrosoftSDL-ThreatModeling.pdf)

[Understand Threat Modeling - Training \| Microsoft Learn](https://learn.microsoft.com/en-gb/training/modules/introduction-to-secure-devops/7-understand-threat-modeling)

---
# Threat model, step 1: security requirements and assets

**TLP:AMBER.** Part of the audit dossier. Not committed: handed over to the teaching staff and the group only inside the encrypted archive of #55.

## Overview

- Project: ios-peer-to-peer
- Description: peer to peer text chat between two iOS devices. A registry server only lets two peers learn each other's address; messages travel directly between the devices.
- Version: 0.1, step 1 of 5 (#138)
- Based on: `main` at `b112a533539a8e10a52bf6d48f9b7ec317ed4116` (2026-12-05)
- Last updated: 2026-12-05

Structure and ID prefixes (A assets, E external dependencies, S stakeholders) follow the [MDN threat modeling guide](https://developer.mozilla.org/en-US/docs/Web/Security/Threat_modeling). MDN has no prefix for requirements, non goals or assumptions, so this document adds SR, NG and AS, and leaves T (threats) and R (responses) to the later steps.

Sources are cited as `file § Section`. Code paths are relative to the repository root. An issue number marks work that is specified but not implemented at the commit above.

## Scope

This model covers the iOS app, the Dart client package and the Go registry server, as specified in `docs/` and implemented at the commit above. Components, data flows and trust boundaries are step 2 (#139); threats are step 3 (#140).

Out of scope unless they directly affect the project: iOS and the device hardware, the Flutter and Dart runtimes, the network, and the host the registry runs on. They are listed as external dependencies below. The Android and macOS targets are development and demo targets only.

## Assets

| ID  | Asset | Description | Where it lives | Matters |
|-----|-------|-------------|----------------|---------|
| A1  | Identity signing private key | P-256 key that proves the identity: registry `AUTH`, address blobs, peer handshake, messages and acks | Secure Enclave; its wrapped blob in the Keychain | Integrity, confidentiality |
| A2  | Agreement private key | P-256 key that opens address blobs and unwraps message keys. Software key, not in hardware | Keychain; app process memory while in use | Confidentiality |
| A3  | Identity baseline | The last known public keys, used to detect that the identity key was replaced | Keychain | Integrity |
| A4  | Contact cards | Contacts' public signing and agreement keys from the in person scan, and the ids derived from them | App storage (#34, #35) | Integrity |
| A5  | Messages and outbox | Received and sent messages, unacked outbox, per conversation sequence counters | Message store (#40) | Confidentiality, integrity |
| A6  | Store key | Key that encrypts the message store | Not designed yet (#96) | Confidentiality |
| A7  | Session keys | Ephemeral private keys and the keys derived from them for one peer session | App process memory, for the session only (#62) | Confidentiality |
| A8  | Peer addresses | Host and port of the user and of each contact, sealed per contact as address blobs | Registry memory, sealed; app, opened | Confidentiality, integrity, availability |
| A9  | Registry TLS private key | `server.key`, the key behind the self-signed registry certificate | Registry host file | Confidentiality |
| A10 | Pinned registry fingerprint | SHA-256 of the registry certificate that the client accepts | App build (#58); `client/lib/src/registry_client.dart` (`connect`) | Integrity |
| A11 | Registry availability | The service that lets peers find each other at all | Registry host | Availability |

## External dependencies

| ID | Dependency | Notes |
|----|------------|-------|
| E1 | iOS, Secure Enclave and Keychain | Assumed to keep enclave keys unexportable, enforce Keychain accessibility classes and keep the app sandbox. See AS1, AS2 |
| E2 | Flutter engine and Dart runtime | Run all app and client code, including the platform channel to the Swift plugin |
| E3 | Dart packages | `pointycastle` (all client cryptography) and `async`, versions pinned in `client/pubspec.lock` and `app/pubspec.lock` |
| E4 | Go standard library | `crypto/tls`, `crypto/ecdsa`, `crypto/rand`. The registry has no other dependency (`registry-server/go.mod`) |
| E5 | Build toolchain | Xcode, Flutter 3.50, Dart 3.14, Go 1.27, GitHub Actions runners. See AS8 |
| E6 | Network | Internet or LAN between the devices and the registry, and between two devices. Untrusted |
| E7 | Registry host | Machine and operating system that run the registry and store `server.key` |

## Stakeholders

| ID  | Stakeholder       | Interests / potential harm                                                               |
| --- | ----------------- | ---------------------------------------------------------------------------------------- |
| S1  | User              | Messages stay private, nobody can speak as them, their identity survives normal use      |
| S2  | Contact           | Messages really come from the user; their own address is shared only with their contacts |
| S3  | Registry operator | Server key stays secret, service stays up, holds nothing it could be asked to disclose   |
| S4  | Development group | A dossier that only claims what is verified                                              |
| S5  | Teaching staff    | Receive and assess the dossier                                                           |
| S6  | Cross audit team  | Their weaknesses, carried in our dossier, are not disclosed                              |

## Security requirements

Each requirement states one testable criterion, checked as written in step 5 (#142). Status is at the commit above:

- **In code**: implemented on `main`.
- **Partial**: part of it is in code; the note under the table says which part.
- **Planned**: specified, not implemented; the issue tracks the work.

### Registry channel and authentication

| ID | Requirement | Source | Assets | Status |
|----|-------------|--------|--------|--------|
| SR1 | The registry accepts TLS 1.3 only; a plaintext or older TLS client is dropped during the handshake | `docs/protocol.md` § Transport; `registry-server/main.go` | A8, A9 | In code |
| SR2 | The client closes the connection unless the SHA-256 of the presented certificate equals the pinned fingerprint, checked on every connection and outside `onBadCertificate` | `client/README.md` § Certificate pinning; `client/lib/src/registry_client.dart` | A10 | In code |
| SR3 | Registry authentication uses a fresh 32 byte random nonce per `HELLO`, valid 30 seconds, scoped to its connection, and consumed by any `AUTH`, successful or not | `docs/protocol.md` § Handshake; `registry-server/identity.go` | A1 | In code |
| SR4 | `AUTH` carries an ECDSA P-256 signature over SHA-256(`"ios-registry-auth-v1"` ‖ nonce), as 64 bytes `r` ‖ `s`; DER is refused | `docs/protocol.md` § Handshake; `registry-server/identity.go` | A1 | In code |

### Identity and keys on the wire

| ID | Requirement | Source | Assets | Status |
|----|-------------|--------|--------|--------|
| SR5 | An id is hex(SHA-256(signing public key ‖ agreement public key)), derived by the receiver from the keys and never read from the wire: the registry derives it from `HELLO`, a contact card derives it from its keys | `docs/protocol.md` § Identity; `client/README.md` § Contact cards; `registry-server/identity.go`; `client/lib/src/contact_card.dart` | A1, A4 | In code |
| SR6 | An id sent in a session handshake is only a lookup, refused unless it equals the id derived from the contact's card | `docs/session.md` § Refusals | A1, A4 | Planned (#62) |
| SR7 | The client fails `connect` if the id returned by the registry differs from the locally derived one | `client/README.md` § Identity | A1 | In code |
| SR8 | Ids are compared on all 32 bytes, never on a displayed prefix | `docs/protocol.md` § What this protects, and what it does not | A4 | In code |
| SR9 | A public key is accepted only if it is 65 bytes, uncompressed x963 with leading `0x04`, and a point on P-256 | `docs/protocol.md` § Handshake; `client/README.md` § Contact cards; `docs/session.md` § Refusals | A1, A4 | Partial |

Notes:

- SR9: checked in code for the registry handshake and contact cards; the session handshake check is planned (#62).

### Address exchange

| ID | Requirement | Source | Assets | Status |
|----|-------------|--------|--------|--------|
| SR10 | A blob's owner is the authenticated id of the connection that published it, and `FETCH` returns only the blob that owner published for the requesting id | `docs/protocol.md` § Address exchange; `registry-server/registry.go` | A8 | In code |
| SR11 | An address blob is opened only if it was sealed to the local agreement key, its signature matches the expected contact, no byte changed, and its timestamp is at most 24 hours old and at most 5 minutes in the future | `client/README.md` § Address blobs; `docs/protocol.md` § Blob contract; `client/lib/src/address_blob.dart` | A8 | In code |
| SR12 | The registry keeps no state at rest: blobs live in memory, are dropped when the connection that published them closes, and no public key directory exists | `docs/protocol.md` § Lifetime; `registry-server/README.md` § State | A8 | In code |
| SR13 | The registry bounds its resources: 2048 bytes per line, 10 seconds from accept to `AUTH`, 10 `HELLO` per connection, 1024 encoded characters per blob, 64 recipients per identity, 1024 connections server wide | `docs/protocol.md` § Transport, § Address exchange; `registry-server/main.go`; `registry-server/registry.go` | A11 | Partial |

Notes:

- SR13: every bound listed is in code. The per source limit and the idle limit stated in the same section are intent, not implemented.

### Signed structures and peer session

| ID | Requirement | Source | Assets | Status |
|----|-------------|--------|--------|--------|
| SR14 | Every signed structure is a domain prefix followed by fields each prefixed with a big endian `uint32` length, with a different prefix per structure, so two different contents never produce the same signed bytes | `docs/chat.md` § Encoding; `docs/session.md` § Steps; `client/README.md` § Address blobs | A1, A5, A8 | Partial |
| SR15 | A session is accepted only after both key confirmations verify, compared in constant time; a valid signature alone never opens a session | `docs/session.md` § Confirmation and replay | A7 | Planned (#62) |
| SR16 | A failed handshake wipes the ephemeral private key and every key derived from it | `docs/session.md` § Refusals | A7 | Planned (#62) |
| SR17 | After the handshake, every `message` and `ack` payload is sealed with AES-GCM under the key of its direction, nonce `0x00000000` ‖ counter, the 8 header bytes as associated data | `docs/session.md` § Sealed payloads | A5, A7 | Planned (#36, #62) |
| SR18 | A receiver never lowers the payload counter it expects | `docs/session.md` § Sealed payloads | A5, A7 | Planned (#62) |

Notes:

- SR14: in code for address blobs; planned for the session handshake (#62), messages and acks (#39).

### Messages

| ID | Requirement | Source | Assets | Status |
|----|-------------|--------|--------|--------|
| SR19 | A message body is encrypted with AES-GCM under a fresh random 32 byte key per message, wrapped to the recipient's agreement key through a fresh ephemeral; `keys` holds exactly one entry, for the local identity | `docs/chat.md` § Body and the message key | A2, A5 | Planned (#39) |
| SR20 | A message is accepted only if its signature verifies under the author's card | `docs/chat.md` § Message | A4, A5 | Planned (#39) |
| SR21 | A message is accepted only if its `seq` is exactly the expected one; a gap is held and shown to the user | `docs/chat.md` § Ordering and gaps | A5 | Planned (#39) |
| SR22 | A duplicate `msg_id` is dropped | `docs/chat.md` § Ordering and gaps | A5 | Planned (#39) |
| SR23 | A counter reset is accepted only after the user acknowledges it | `docs/chat.md` § Ordering and gaps | A5 | Planned (#39) |
| SR24 | The message store is encrypted under a key that never leaves the device and never enters a backup | `docs/chat.md` § Ordering and gaps | A5, A6 | Planned (#40, #96) |

### Contacts

| ID | Requirement | Source | Assets | Status |
|----|-------------|--------|--------|--------|
| SR25 | A contact enters only from an in person QR scan validated by `ContactCard.decode` | `README.md` § Security model; `client/README.md` § Contact cards | A4 | Partial |
| SR26 | A changed key for a known contact raises an alert and is never accepted silently | `docs/protocol.md` § What this protects, and what it does not | A4 | Planned (#34, #35) |

Notes:

- SR25: `ContactCard.decode` is in code; scanning is planned (#34, #35).

### Key custody on the device

| ID | Requirement | Source | Assets | Status |
|----|-------------|--------|--------|--------|
| SR27 | The signing private key is created in the Secure Enclave and is never exported, serialised or stored as a scalar; only its 65 byte public key leaves the plugin | `docs/session.md` § Signing key lifecycle; `app/ios/Runner/SecureEnclaveSigningPlugin.swift` | A1 | In code |
| SR28 | Keychain items holding the wrapped signing key, the agreement key and the baseline use `kSecAttrAccessibleWhenUnlockedThisDeviceOnly` | `app/ios/Runner/SecureEnclaveSigningPlugin.swift` (`storeValue`) | A1, A2, A3 | In code |
| SR29 | Using the signing key requires Face ID enforced by the key itself (`.biometryCurrentSet`), with the key reloaded through an `LAContext` | #32 | A1 | Planned (#32) |
| SR30 | An invalidated signing key leads to an explicit re-enrolment, never a silent new identity | #32 | A1, A3 | Planned (#32) |
| SR31 | A release build signs only with a hardware-backed key and cannot construct a software identity; any software identity is debug only, behind a compile time constant, with no runtime switch | `docs/session.md` § Signing key lifecycle; `app/lib/app_identity.dart` | A1 | Partial |
| SR32 | Deleting the identity removes the signing key, the agreement key, contact cards, conversations and pending deliveries, after confirmation | `docs/session.md` § Signing key lifecycle | A1, A2, A4, A5 | Planned (#79) |

Notes:

- SR31: the app refuses to start without secure hardware. The software `Identity` is still exported by the client package (#33).

## Non goals

Accepted by design. Step 4 (#141) records each one as an accepted risk, so it is never reported as a missing control.

| ID   | Non goal                                                        | Reason                                                                                                                                        | Source                                                                              |
| ---- | --------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------- |
| NG1  | Offline delivery                                                | Both peers must be online at once; there is no relay or store and forward                                                                     | `docs/chat.md` § Acknowledgement                                                    |
| NG2  | Proving that a message was not received or not read             | A recipient can always withhold an ack, and an ack states delivery to the device, not reading                                                 | `docs/chat.md` § What is not proven                                                 |
| NG3  | Completeness of a conversation                                  | A withheld last message leaves no gap; two participants have no third witness                                                                 | `docs/chat.md` § What is not proven                                                 |
| NG4  | Hiding a user's address from their contacts                     | A direct connection needs a destination                                                                                                       | `docs/protocol.md` § What this protects, and what it does not                       |
| NG5  | Hiding IP addresses and the contact graph from the registry     | The registry sees source addresses and which ids publish to which                                                                             | `docs/protocol.md` § What this protects, and what it does not                       |
| NG6  | Proving the person behind a device                              | An enclave key proves the device, not the person                                                                                              | `README.md` § Security model                                                        |
| NG7  | Key revocation                                                  | Nothing can announce that a key is no longer valid; a contact learns of a new key only by rescanning in person, and a changed key is an alert | `docs/protocol.md` § What this protects, and what it does not                       |
| NG8  | Recovering an identity after a lost device                      | The key cannot leave the Secure Enclave, so a new device means a new identity and every contact rescans                                       | `docs/session.md` § Signing key lifecycle                                           |
| NG9  | Rotating the identity key                                       | The id is derived from both public keys, so a rotated key is a new identity, not a new version of the old one                                 | `docs/protocol.md` § Identity                                                       |
| NG10 | Retiring an identity on other devices                           | Deletion is local; it cannot remove the identity from a contact's list or from messages already delivered                                     | `docs/session.md` § Signing key lifecycle                                           |
| NG11 | Rekeying and post compromise recovery within a session          | A session lives as long as its connection, which iOS ends when the app is suspended                                                           | `docs/session.md` § What the session does not give                                  |
| NG12 | Protecting stored messages from an unlocked, compromised device | Session keys protect recorded traffic, not storage; a device in an attacker's hands while unlocked can read what it can display               | `docs/session.md` § What the session does not give; `docs/chat.md` § What is proven |
| NG13 | Trusted time                                                    | Clocks are not verified; only `seq` orders messages                                                                                           | `docs/chat.md` § What is not proven                                                 |
| NG14 | Groups, media and history sync                                  | Cut from scope                                                                                                                                | `docs/chat.md` § What was cut, and why                                              |

## Assumptions

What is trusted, and what happens if that trust is wrong.

| ID  | Assumption                                                                                                                                                                                        | If false                                                                                                                                                  |
| --- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------- |
| AS1 | The Secure Enclave never releases a private key and signs only for the app that created the key                                                                                                   | Anyone can sign as the user: registry `AUTH`, blobs, handshakes and messages (A1)                                                                         |
| AS2 | iOS enforces the app sandbox and Keychain accessibility classes, and keeps `ThisDeviceOnly` items out of backups                                                                                  | Another app or a backup reads the agreement key and, later, the store key (A2, A6)                                                                        |
| AS3 | The user scans the card of the person they mean to add, in person                                                                                                                                 | An attacker's key is stored as a contact and every check passes for it (A4)                                                                               |
| AS4 | A contact's device is not compromised                                                                                                                                                             | Messages from that contact can be forged, and messages to it read (`docs/chat.md` § What is proven)                                                       |
| AS5 | The user's device is not compromised while unlocked                                                                                                                                               | The attacker uses the keys as the app does and reads every stored message (A1, A2, A5)                                                                    |
| AS6 | P-256 ECDSA and ECDH, SHA-256, HKDF and AES-GCM are secure, and each platform's random source is (`crypto/rand`, `Random.secure()` seeding Fortuna, CryptoKit)                                    | Signatures, seals and nonces lose their meaning: every requirement above fails                                                                            |
| AS7 | The fingerprint pinned in the build is that of the operator's certificate, and `server.key` never leaves the registry host                                                                        | The registry can be impersonated: it can withhold or replay sealed blobs and deny service, but still cannot read a blob or claim an id (A8, A9, A10, A11) |
| AS8 | The build toolchain (Xcode, Flutter and Dart SDKs, Go toolchain, GitHub Actions runners) and the dependencies (`pointycastle`, `async`, the Go standard library) are not malicious or compromised | Code shipped in the app or the server can do anything they can, including signing with the enclave key while the app runs                                 |
| AS9 | Device clocks are within minutes of the real time                                                                                                                                                 | A stale address is accepted or a fresh one refused (SR11); message timestamps are advisory anyway                                                         |
