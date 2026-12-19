from drive_patch import once

def patch_theme(s):
    start=s.index('"Emerald Pulse":')
    end=s.index('\n}',start)
    s=s[:start]+'''"Emerald Depth":dict(bg="#EDF8F5",text="#123C37",label="#35665D",button="#087D66",border="#C0DED1",hover="#D7EEE5",hoverborder="#129E82",disabled="#E5EFEB",muted="#789991",field="#FAFFFD",selection="#BBE7D7",accent="#087D66",heading="#156B5B",primary="#087D66",primaryborder="#16AA8C",pressed="#CAEBDC",track="#D3E5DE",buttontext="#106653",panel="#CBEDE4",pulse="#D04D69",secondary="#168CC0",gradient="#E5F8DA"),
"Neon Ribbon":dict(bg="#080B13",text="#EDF7FF",label="#ADBDD9",button="#274281",border="#263452",hover="#142039",hoverborder="#69E7F5",disabled="#141A29",muted="#687690",field="#101724",selection="#203D64",accent="#6AE6F9",heading="#9CECFA",primary="#3077A5",primaryborder="#6BDFFF",pressed="#1D2E4C",track="#203047",buttontext="#EDF7FF",panel="#12192D",pulse="#FF6A9E",secondary="#B19AFF",gradient="#17142C"),
"Christmas Glow":dict(bg="#081E1D",text="#FFF8E9",label="#D0E3D8",button="#286247",border="#376A53",hover="#1D4136",hoverborder="#F3D28C",disabled="#15332D",muted="#7F9D90",field="#112E29",selection="#2A5D48",accent="#F6D797",heading="#FFECB4",primary="#2E7955",primaryborder="#D5B566",pressed="#254D3C",track="#25483A",buttontext="#FFF8E9",panel="#173D30",pulse="#FF7180",secondary="#70DFC0",gradient="#302D25"),
'''+s[end:]
    s=once(s,'{"Aurora Cloud":"Aurora Flow",','{"Emerald Pulse":"Emerald Depth","Aurora Cloud":"Aurora Flow",')
    s=once(s,'QFrame#topStrip {{background:', '''QComboBox#renderMode {{min-width:100px;padding:5px 8px;font-weight:600;}}
QFrame#topStrip {{background:''')
    # Panel and button themes already supply readable static fallback in economy mode.
    compile(s,'themes.py','exec')
    return s
