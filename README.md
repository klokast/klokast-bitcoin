# Klokast Bitcoin node

This is a [Klokast](https://github.com/klokast/klokast-box) connector. It
installs `<box>-bitcoin`: one VM that runs Tor and a Bitcoin Core node
(`bitcoind`). The node checks the block chain itself, relays blocks and
transactions, and accepts inbound peers through its own onion service. When
you enable it, the wallet app [Sparrow](https://sparrowwallet.com) of your
users can use the node from the Tailnet.

- bitcoind connects only through Tor, also to peers with a public address. The
  zone lets only TCP 443 out, so Tor uses only relays on that port.
- The node holds no private key, so it cannot spend money. A Sparrow wallet
  keeps its keys on the computer of its user, or on a hardware wallet.
- The data disk keeps the chain, the wallets of Sparrow, the Tor state and
  the onion key when the VM is rebuilt, so the onion address stays the same.
- The VM lets in only the RPC from the Tailnet. It lets out only Tor and
  Tailscale, and bitcoind reaches only Tor.
- The VM has no login, SSH server or package manager.

## Before you install: choose the disk

The full block chain needs about 914 GB at the end of 2026, and it grows by
about 100 GB each year; see the [size of each year](#size-of-the-blocks-of-each-year).
Choose one of these two:

1. **A full node (recommended).** Get a 2 TB SSD for the box. Set
   `prune-mib=0` and `data-size-gib=1200` or more. Sparrow can then use any
   wallet, also an old wallet that you restore from its seed words.
2. **A pruned node.** If the box has less free space, the node must prune: it
   keeps only the most recent blocks. The default `prune-mib=10000` keeps
   about one month of blocks, on a data disk of 40 GiB. Tell your users the
   limits below.

You can make the data disk larger later, but never smaller. Leave about
30 GiB of the disk free of blocks for the chain state and its growth. A larger
`prune-mib` does not bring back blocks that the node deleted: it keeps more
blocks from that time on. Thus set it before the first download ends. For all
old blocks, a pruned node must download the full chain again.

In both cases, the first download and check of the chain through Tor takes
some days.

### Size of the blocks of each year

To show the full history of a wallet, the node must keep all blocks since the
first transaction of that wallet. Find the year of that transaction: the last
column is the space for the blocks from the start of that year.

| Year | Blocks of the year (GB) | From the start of the year to the end of 2026 (GB) |
| --- | ---: | ---: |
| 2009-2012 | 5 | 914 |
| 2013 | 11 | 909 |
| 2014 | 17 | 898 |
| 2015 | 30 | 881 |
| 2016 | 49 | 851 |
| 2017 | 61 | 802 |
| 2018 | 55 | 741 |
| 2019 | 67 | 686 |
| 2020 | 72 | 619 |
| 2021 | 74 | 547 |
| 2022 | 72 | 473 |
| 2023 | 106 | 401 |
| 2024 | 102 | 295 |
| 2025 | 96 | 193 |
| 2026 | 97 | 97 |

The values are estimates from December 2026, in GB of 10^9 bytes, as on the
label of an SSD. They are the size of the blocks plus 15% for the undo data
that Bitcoin Core keeps with them, as measured on a pruned node.

To calculate the parameters, first add 100 GB to the value of the last column
for each year that the node must run after 2026. This is necessary because
`prune-mib` is a size, not a date: with each new block, a pruned node deletes
its oldest blocks. Then:

- `prune-mib` = GB x 954, or `0` for a full node.
- `data-size-gib` = GB x 0.93 + 30.

For example, for a wallet from 2024 and two more years, the node needs
295 + 200 = 495 GB: `prune-mib=472230` and `data-size-gib=491`. The SSD must
also hold the Platform and the other applications of the box.

## Limits for your users

- **Only Sparrow.** The node opens the Bitcoin Core RPC for the methods that
  Sparrow uses, and for no other method. Other wallet apps need an Electrum
  server, which this connector does not have; see
  [Electrum server](#electrum-server).
- **Pruned node: only recent wallets.** Sparrow can find only the
  transactions in the blocks that the node keeps. A new wallet works. A wallet
  with transactions older than the kept blocks, for example a wallet that you
  restore from its seed words, does not show its full history or its full
  balance. Use a full node for such wallets.
- **One password for all users.** All users share one RPC user and one
  password. Sparrow keeps the public keys (descriptors) of each wallet in one
  shared wallet of the node, `cormorant`. Each user of the node can read the
  descriptors, and so the balance and the history, of the wallets of the other
  users. Give the password only to persons who accept this.
- **Only the Tailnet.** The Bitcoin Core RPC has no TLS: on the home LAN, a
  device that reads the traffic, for example on the Wi-Fi, could read the
  password and the descriptors. Thus the node has no home LAN access. Each
  Sparrow user needs Tailscale, which encrypts the traffic.

### Electrum server

This connector is for users who trust each other enough to share the
information above, so no Electrum server is planned for it. If you want one,
for other wallet apps or to keep the wallets of your users private from each
other, make a fork of this repository that adds the server, and merge the
changes of this repository into it.

Prefer [electrs](https://github.com/romanz/electrs) to Fulcrum: Alpine 3.25
has a package for electrs but not for Fulcrum, and a connector can install
only Alpine packages and its own files. electrs also needs no `txindex` and
has a smaller index, about 10% of the size of the chain. Both need a full
node (`prune-mib=0`).

## Parameters

Set each parameter with `--set ID=VALUE` on `kk connector add` or
`kk connector update` (see the
[connector parameters](https://github.com/klokast/klokast-box/blob/main/doc/connectors.md#parameters)).

| Parameter | Default | Meaning |
| --- | --- | --- |
| `prune-mib` | `10000` | The blocks that the node keeps, in MiB: `0` (all, a full node) or from `550`. |
| `data-size-gib` | `40` | The size of the data disk in GiB, from 30. It can only grow. A full node needs 1200 or more. |
| `tailnet-rpc` | `false` | `true`: Sparrow of each member of `group:family` and `group:operators` on the Tailnet can use the node. |
| `rpcauth` | none | The `rpcauth` line of the shared RPC user. Needed when `tailnet-rpc` is `true`. |

### The rpcauth parameter

The `rpcauth` line holds a salt and a hash of the password, not the password.
It goes into the Klokast Instance; the password does not. Let `kk` make it:
`--new-rpcauth rpcauth=USER`, for example `--new-rpcauth rpcauth=sparrow`.
After you confirm your trust, `kk` puts a new password on the clipboard. Save
it in Passwords as a new entry, in a shared group if your Sparrow users need
it. Then `kk` clears the clipboard and asks you to paste the saved copy back.
It publishes only when the copy is correct. Use the same option on
`kk connector update` to replace the password.

## Install

The box needs a free address in the zone `dmz`, and the size of the data disk
plus 4 GiB free in its volume group. For a pruned node with Tailnet access:

```sh
kk connector add bitcoin \
  --repository https://github.com/klokast/klokast-bitcoin \
  --commit COMMIT --key KEY --box BOX \
  --set tailnet-rpc=true --new-rpcauth rpcauth=sparrow
```

`COMMIT` is the full commit ID of a release. `KEY` is the public key of the
maintainer. A development deployment can omit the key. The command shows what
the connector asks for, and you confirm that you trust it. See the
[connector documentation](https://github.com/klokast/klokast-box/blob/main/doc/connectors.md).

`kk connector remove bitcoin` removes the VM and keeps the data disk.

## Connect Sparrow

In Sparrow 2.5.7 or later, open the settings: on macOS **Sparrow** >
**Settings...** (Command-comma), on Windows and Linux **File** >
**Settings...**. Select **Server** on the left, then the type
**Bitcoin Core**. Under **Bitcoin Core RPC**, set:

- **URL**: `<box>-bitcoin`.
- **Port**: `8332`.
- **Use Proxy**: off. The Tailnet is not Tor.
- **Authentication**: **User / Pass**, with the user name and the password
  of the entry in Passwords.

Then click **Test Connection**. On a pruned node, give a new wallet a start
date (birth date) that is newer than the kept blocks.

## Check the node

`kk status <box>-bitcoin` shows the newest block of the node and its age. The
check fails when the node added no block for three hours, for example while Tor
finds no connection.

## Files

| File | Purpose |
| --- | --- |
| `platform-resources.yml` | The manifest: the parameters, the VM, its data disk, its network flows and its image recipe |
| `vm/bitcoin-node.openrc` | The service: it checks the parameters, loads the filter, prepares the data directories, then starts Tor and bitcoind |
| `vm/torrc` | Tor: a client with a SOCKS port and a control port, only on 127.0.0.1 |
| `vm/bitcoin.conf` | bitcoind: all connections through Tor, an onion service, no RPC method without an allowlist |
| `vm/bitcoin-node.nft` | What each account can reach: Tor and Tailscale the Internet, bitcoind only Tor |
| `vm/operation` | The operation `health` |
| `tests/test_bitcoin.py` | Tests: `python3 -m unittest discover -s tests` |

## Accounts

Tor runs as `tor`. bitcoind runs as `bitcoin` with the group `tor`, only to read
the control cookie of Tor (`/run/tor/control.authcookie`). With it, bitcoind
creates its onion service; it cannot read the Tor data directory.

## Known limits

- The Alpine package `bitcoin` 30.x also contains `bitcoin-gui`, so the image
  holds the Qt, Mesa and LLVM libraries (about 96 packages, 390 MiB). Nothing
  starts them, and the image is read-only. When Alpine moves `bitcoin-gui`
  into `bitcoin-qt`, the next build of the VM leaves them out; the connector
  does not change.
- At a power cut, bitcoind loses the chain state work since its last flush
  (at most about 2 GiB of cache) and does it again at the next start.
