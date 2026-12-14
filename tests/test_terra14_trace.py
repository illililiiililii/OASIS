import csv
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class TraceSummary(unittest.TestCase):
    def test_message_costs_and_wrapped_ticks(self):
        rows = ['1 trace_assembly_begin 1 4294967290', '1 trace_assembly_end 1 3',
                '1 trace_push_begin 1 4', '1 trace_push_end 1 14',
                '1 trace_decode_cost 1 6', '1 trace_copy_cost 1 2', '1 trace_send_cost 1 1',
                '1 trace_ack_begin 1 15', '1 trace_ack_end 1 18', '1 trace_dropped 0 9']
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as tmp:
            log, output = Path(tmp)/'field.log', Path(tmp)/'result.csv'
            log.write_text('\n'.join(rows)+'\n',encoding='ascii')
            subprocess.run([sys.executable,'-B',str(root/'tools/terra14_trace_summary.py'),
                            str(log),'--output',str(output)],check=True)
            with output.open(newline='',encoding='utf-8') as f:
                row,=csv.DictReader(f)
            self.assertEqual([row[k] for k in ('assembly_ms','push_ms','ack_ms',
                             'assembly_end_to_ack_end_ms','decode_ms','copy_ms','send_ms')],
                             ['9','10','3','15','6','2','1'])


if __name__ == '__main__':
    unittest.main()
