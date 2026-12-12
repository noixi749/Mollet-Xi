# ネットクラス（太さ・すき間）を .kicad_pro に書く
import json
CLASSES = {
    'Default': dict(clearance=0.2, track_width=0.25),
    'Power': dict(clearance=0.25, track_width=0.6),
    'HV': dict(clearance=1.0, track_width=1.0),
}
PATTERNS = [('Power', n) for n in ('VIN12', 'VBAT', 'V5', 'V5S', 'U2IN', 'SW', 'GND', 'V3', 'OUT1', 'OUT2')] + [('HV', 'COIL')]
def write(path):
    base = dict(bus_width=12, diff_pair_gap=0.25, diff_pair_via_gap=0.25, diff_pair_width=0.2, line_style=0,
                microvia_diameter=0.3, microvia_drill=0.1, pcb_color='rgba(0, 0, 0, 0.000)',
                schematic_color='rgba(0, 0, 0, 0.000)', via_diameter=0.6, via_drill=0.3, wire_width=6)
    classes = []
    for name, d in CLASSES.items():
        c = dict(base); c.update(d); c['name'] = name; classes.append(c)
    pro = {
        'board': {'design_settings': {'rules': {'min_clearance': 0.15, 'min_track_width': 0.2, 'min_via_diameter': 0.5,
                                                 'min_through_hole_diameter': 0.3, 'min_copper_edge_clearance': 0.3,
                                                 'min_hole_clearance': 0.25, 'min_hole_to_hole': 0.25,
                                                 'min_via_annular_width': 0.1, 'min_silk_clearance': 0.0,
                                                 'min_text_height': 0.6, 'min_text_thickness': 0.1}}},
        'meta': {'filename': path.split('/')[-1], 'version': 1},
        'net_settings': {'classes': classes, 'meta': {'version': 3}, 'net_colors': None, 'netclass_assignments': None,
                         'netclass_patterns': [{'netclass': c, 'pattern': p} for c, p in PATTERNS]},
    }
    json.dump(pro, open(path, 'w'), indent=2)
if __name__ == '__main__':
    import sys; write(sys.argv[1])
