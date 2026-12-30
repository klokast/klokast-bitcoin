"""Run the health program of the VM with BusyBox sh and fake tools, and check the recipe."""
from pathlib import Path
import datetime
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SHELL = [str(Path(shutil.which('busybox')).resolve()), 'sh']
TIP = ("%s UpdateTip: new best=00000000000000000001 height=930000 version=0x20000000 log2_work=96.1 tx=1300000000 "
       "date='2026-12-28T11:58:30Z' progress=0.999998 cache=12.0MiB(90000txo)\n")


class HealthTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='bitcoin-')
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        (self.root / 'bitcoin').mkdir()
        (self.root / 'conf').write_text('KLOKAST_DATA_DIR=%s\n' % self.root)

    def health(self, log, running='tor bitcoind'):
        (self.root / 'bitcoin/debug.log').write_text(log)
        tool = self.root / 'pidof'
        tool.write_text('#!/bin/sh\ncase " %s " in *" $1 "*) echo 7 ;; *) exit 1 ;; esac\n' % running)
        tool.chmod(0o755)
        # The VM has the tools of BusyBox: its `date` has its own option -D.
        date = self.root / 'date'
        date.write_text('#!/bin/sh\nexec %s date "$@"\n' % SHELL[0])
        date.chmod(0o755)
        result = subprocess.run([*SHELL, str(ROOT / 'vm/operation'), 'health'], capture_output=True, text=True, timeout=30,
                                env={'PATH': '%s:/usr/bin:/bin' % self.root, 'BITCOIN_CONF': str(self.root / 'conf')})
        self.assertEqual(result.stderr, '')
        return result.returncode, result.stdout

    def tip(self, minutes):
        time = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(minutes=minutes, seconds=5)
        return TIP % time.strftime('%Y-%m-%dT%H:%M:%SZ')

    def test_the_age_of_the_newest_block_decides(self):
        other = '2026-12-28T12:00:00Z [background validation] UpdateTip: new best=0 height=1 progress=0.1 cache=0\n'
        self.assertEqual(self.health(self.tip(500) + self.tip(12) + other),
                         (0, 'The node added block 930000 12 minutes ago. It has checked the part 0.999998 of the chain.\n'))
        code, text = self.health(self.tip(200))
        self.assertEqual(code, 1)
        self.assertIn('200 minutes ago', text)

    def test_a_node_without_a_block_or_a_program_says_so(self):
        self.assertEqual(self.health('2026-12-28T12:00:00Z Loading block index...\n'),
                         (1, 'The node added no block since its start. Its last lines:\n2026-12-28T12:00:00Z Loading block index...\n'))
        self.assertEqual(self.health(self.tip(1), running='bitcoind'), (1, 'tor does not run.\n'))


class RecipeTest(unittest.TestCase):
    def test_the_data_disk_keeps_its_owners_and_the_filter_of_the_platform_stays(self):
        manifest, service = ((ROOT / name).read_text() for name in ('platform-resources.yml', 'vm/bitcoin-node.openrc'))
        self.assertIn('- {name: bitcoin, number: 2001}\n          - {name: tor, number: 2002}\n', manifest)
        # A data disk of an older release has files with other owners, which change before a daemon starts.
        self.assertLess(service.index('! -user bitcoin -exec chown -h bitcoin:tor {} +'), service.index('ebegin "Starting Tor"'))
        self.assertNotIn('flush ruleset', (ROOT / 'vm/bitcoin-node.nft').read_text())

    def test_ipv6_carries_only_tailscale(self):
        rules = (ROOT / 'vm/bitcoin-node.nft').read_text().splitlines()
        rules = [line.strip() for line in rules if line.strip().startswith('oifname "eth0"')]
        # The IPv6 rules come first: the rule for TCP 443 has no address family.
        self.assertEqual(rules[:3], [
            'oifname "eth0" icmpv6 type { nd-neighbor-solicit, nd-neighbor-advert } accept',
            'oifname "eth0" ip6 daddr 2000::/3 udp sport $tailscale_port udp dport { 3478, 41641-41651, 42000-43023 } '
            'meta skuid "root" accept',
            'oifname "eth0" meta nfproto ipv6 reject with icmpx admin-prohibited'])
        self.assertIn('--define tailscale_port="$KLOKAST_TAILSCALE_PORT"', (ROOT / 'vm/bitcoin-node.openrc').read_text())


if __name__ == '__main__':
    unittest.main()
