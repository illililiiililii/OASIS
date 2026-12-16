"""Read-only synthetic protected CMD24 probe for an exact Git revision."""
import json
import tempfile
from oasis_perf_mmc_powerloss import load


def main():
    cls, digest = load('465a02e')
    with tempfile.TemporaryFile() as image:
        image.write(bytes(4096))
        image.flush()
        rows = []
        for allowed, csre in ((None, 0), (None, 1 << 26), ((1, 2), 1 << 26)):
            card = cls(image, writable_lbas=allowed)
            card.state = 4
            card.write(0x134, 4, 0xffffffff)
            card.write(0x138, 4, 0xffffffff)
            card.write(0x024, 4, csre)
            card.write(0x104, 4, 512)
            card.write(0x108, 4, 3)
            card.write(0x10c, 4, (24 << 24) | (1 << 21))
            before = {'response': card.read(0x110, 4), 'status': card.read(0x130, 4),
                      'irq': card.irq_pending(), 'lba': card.write_lba,
                      'outcomes': dict(card.write_outcomes)}
            card.write(0x130, 4, card.CC)
            after = {'status': card.read(0x130, 4), 'irq': card.irq_pending(),
                     'overlay': len(card.overlay)}
            assert before['response'] & (1 << 26) and before['status'] == card.CC
            assert before['irq'] and not after['irq'] and not after['status'] and not after['overlay']
            pstate = card.read(0x124, 4)
            card.write(0x120, 4, 0x12345678)
            invalid_data = {'pstate_before': pstate, 'status': card.read(0x130, 4),
                            'overlay': len(card.overlay)}
            assert not pstate & (1 << 10) and not invalid_data['status'] & (1 << 29)
            rows.append({'writable_lbas': allowed, 'csre': card.read(0x024, 4),
                         'before_clear': before, 'after_clear': after, 'invalid_data': invalid_data})
        print(json.dumps({'revision': '465a02e', 'source_sha256': digest,
                          'scope': 'synthetic CMD24; response and controller status, no real device',
                          'cases': rows}, indent=2))


if __name__ == '__main__':
    main()
