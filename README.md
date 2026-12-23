# Klokast Bitcoin node

This is a [Klokast](https://github.com/klokast/klokast-box) connector. It
installs `<box>-bitcoin`: one VM that runs Tor and a pruned Bitcoin Core node
(`bitcoind`). The node checks the block chain itself, relays blocks and
transactions, and accepts inbound peers through its own onion service.

- bitcoind connects only through Tor, also to peers with a public address. The
  zone lets only TCP 443 out, so Tor uses only relays on that port.
- bitcoind has no wallet and no RPC server. It cannot spend or hold money.
- The node is pruned: it keeps about 10 GB of recent blocks and the full chain
  state, on a data disk of 40 GiB. It still downloads and checks the full
  chain once; through Tor this takes days.
- The data disk keeps the chain, the Tor state and the onion key when the VM
  is rebuilt, so the onion address stays the same.
- The VM has no login, SSH server or package manager.

## Install

You need a free address in the zone `dmz` of the box, declared in the Klokast
Instance as `apps.bitcoin.app-vms.node.<box>.vm-ipv4-address`, and 40 GiB free
in the volume group of the box. Then:

```sh
kk connector add bitcoin \
  --repository https://github.com/klokast/klokast-bitcoin \
  --commit COMMIT --key KEY --box BOX
```

`COMMIT` is the full commit ID of a release. `KEY` is the public key of the
maintainer. A development deployment can omit the key. See the
[connector documentation](https://github.com/klokast/klokast-box/blob/main/doc/connectors.md).

`kk connector remove bitcoin` removes the VM and keeps the data disk.

## Files

| File | Purpose |
| --- | --- |
| `platform-resources.yml` | The manifest: the VM, its data disk, its network flows and its image recipe |
| `vm/bitcoin-node.openrc` | The service: it prepares the data directories, then starts Tor and bitcoind |
| `vm/torrc` | Tor: a client with a SOCKS port and a control port, only on 127.0.0.1 |
| `vm/bitcoin.conf` | bitcoind: pruned, no wallet, all connections through Tor, an onion service |

## Accounts

Tor runs as `tor`. bitcoind runs as `bitcoin` with the group `tor`, only to read
the control cookie of Tor (`/run/tor/control.authcookie`). With it, bitcoind
creates its onion service; it cannot read the Tor data directory.

## Known limits

- The Alpine package `bitcoin` also contains `bitcoin-gui`, so the image holds
  the Qt and Mesa libraries (about 390 MiB). Nothing starts them.
- At a power cut, bitcoind loses the chain state work since its last flush
  (at most about 2 GiB of cache) and does it again at the next start.
