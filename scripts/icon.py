"""Render an Android launcher icon from the in-game tyrannosaur."""
from pathlib import Path
from playwright.sync_api import sync_playwright
base=Path(__file__).resolve().parents[1]
with sync_playwright() as p:
 b=p.chromium.launch()
 t=b.new_page(viewport={'width':512,'height':512})
 t.set_content('<style>body{margin:0;background:radial-gradient(circle at 65% 30%,#fefec7,#ffcd4b 62%,#f29522)}img{width:100%;display:block;margin:0;padding-top:1%;filter:drop-shadow(2px 4px 0 #fffdeb) drop-shadow(0 0 4px #5c2a09)}</style>')
 import base64
 data=base64.b64encode((base/'src/stills/rex-portrait.webp').read_bytes()).decode()
 t.evaluate("""async data=>{let i=new Image();i.src='data:image/webp;base64,'+data;await i.decode();document.body.append(i)}""",data)
 t.screenshot(path=str(base/'android/icon.png'))
 b.close()
