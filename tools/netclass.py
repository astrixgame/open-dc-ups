"""Net -> (class, clearance, width) from the project's .kicad_pro net-class patterns (pcbnew.LoadBoard ignores them)."""
import json, fnmatch, os
def load(board_path):
    pro = os.path.splitext(board_path)[0] + '.kicad_pro'
    d = json.load(open(pro))['net_settings']
    cls = {c['name']: (c.get('clearance', 0.2), c.get('track_width', 0.25)) for c in d['classes']}
    pats = d.get('netclass_patterns') or []
    def of(net):
        full = net if net.startswith('/') else '/' + net
        for p in pats:
            if fnmatch.fnmatchcase(full, p['pattern']) or fnmatch.fnmatchcase(net, p['pattern']):
                c = p['netclass']; return (c,) + cls[c]
        return ('Default',) + cls.get('Default', (0.2, 0.25))
    return of
