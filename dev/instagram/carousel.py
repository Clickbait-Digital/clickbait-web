#!/usr/bin/env python3
"""Instagram carousel üretici (Clickbait Dijital).

Kullanım:
    python3 dev/instagram/carousel.py <slaytlar.json> [çıktı_klasörü]

slaytlar.json:
{
  "etiket": "YAPAY ZEKA · HABER",
  "slaytlar": [
    {"tip": "kapak", "ust": "BU HAFTA", "baslik": "ChatGPT'ye <em>yeni</em> özellik", "alt": "İşletmeniz için ne değişti?"},
    {"tip": "metin", "baslik": "Ne çıktı?", "metin": "En fazla 25 kelime."},
    {"tip": "liste", "baslik": "Özetle", "maddeler": ["...", "..."]},
    {"tip": "cta", "baslik": "Kaydedin", "metin": "...", "dugme": "Takip et: @clickbaitdijital"}
  ],
  "kaynak": "Kaynak: openai.com (10.12.2026)"
}

<em>…</em> lime renkle vurgulanır. Her slayt 1080x1350 PNG olarak yazılır
(Google Chrome headless). Görsel dosya yok, yalnızca HTML + yerel font.
"""
import html
import json
import os
import subprocess
import sys
import tempfile

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FONT = os.path.join(KOK, 'site', 'assets', 'fonts')
CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'

CSS = """
@font-face{font-family:PJS;src:url('file://%(f)s/plus-jakarta-sans-latin-ext.woff2') format('woff2');font-weight:200 800}
@font-face{font-family:PJS;src:url('file://%(f)s/plus-jakarta-sans-latin.woff2') format('woff2');font-weight:200 800}
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:1080px;height:1350px;overflow:hidden}
body{font-family:PJS,sans-serif;color:#fff;background:#08122b;position:relative}
.zemin{position:absolute;inset:0;background:
 radial-gradient(900px 700px at 85%% 0%%,rgba(56,120,255,.35),transparent 60%%),
 radial-gradient(700px 600px at 0%% 100%%,rgba(216,248,60,.12),transparent 60%%),
 linear-gradient(180deg,#0b1a3d,#060d20)}
.izgara{position:absolute;inset:0;background-image:radial-gradient(rgba(255,255,255,.07) 1.5px,transparent 1.5px);background-size:36px 36px}
.ust{position:absolute;top:72px;left:120px;right:120px;display:flex;justify-content:space-between;align-items:center;font-size:30px;font-weight:700;letter-spacing:.04em}
.marka{display:flex;align-items:center;gap:14px}
.nokta{width:16px;height:16px;border-radius:50%%;background:#D8F83C;box-shadow:0 0 24px #D8F83C}
.etiket{border:2px solid #D8F83C;color:#D8F83C;border-radius:999px;padding:8px 22px;font-size:24px;letter-spacing:.08em}
.icerik{position:absolute;left:120px;right:120px;top:230px;bottom:230px;display:flex;flex-direction:column;justify-content:center}
.altbar{position:absolute;bottom:72px;left:120px;right:120px;display:flex;justify-content:space-between;font-size:28px;color:rgba(255,255,255,.65);font-weight:600}
em{font-style:normal;color:#D8F83C}
.ustyazi{font-size:34px;font-weight:800;letter-spacing:.12em;color:#D8F83C;margin-bottom:36px}
.kapak h1{font-size:104px;line-height:1.04;font-weight:800;letter-spacing:-.02em}
.kapak p{font-size:44px;line-height:1.3;margin-top:48px;color:rgba(255,255,255,.85);font-weight:500}
.kaydir{margin-top:64px;display:inline-flex;align-self:flex-start;align-items:center;gap:16px;background:#D8F83C;color:#08122b;font-weight:800;font-size:32px;border-radius:999px;padding:18px 34px}
h2{font-size:78px;line-height:1.08;font-weight:800;letter-spacing:-.015em;margin-bottom:44px}
.metin p{font-size:46px;line-height:1.38;color:rgba(255,255,255,.9);font-weight:500}
.metin p+p{margin-top:28px}
ul{list-style:none}
li{font-size:42px;line-height:1.3;font-weight:600;padding:22px 0 22px 70px;position:relative;border-top:2px solid rgba(255,255,255,.12)}
li:last-child{border-bottom:2px solid rgba(255,255,255,.12)}
li:before{content:counter(s);counter-increment:s;position:absolute;left:0;top:22px;width:48px;height:48px;border-radius:12px;background:#D8F83C;color:#08122b;font-size:28px;font-weight:800;display:flex;align-items:center;justify-content:center}
ul{counter-reset:s}
.kart{background:rgba(255,255,255,.06);border:2px solid rgba(255,255,255,.14);border-radius:36px;padding:56px}
.dugme{margin-top:56px;display:inline-block;background:#D8F83C;color:#08122b;font-weight:800;font-size:40px;border-radius:999px;padding:24px 44px}
.kaynak{position:absolute;bottom:130px;left:120px;right:120px;font-size:24px;color:rgba(255,255,255,.5)}
"""


def satir(s):
    """HTML'e güvenli çevir, yalnızca <em> ve <br> etiketlerine izin ver."""
    t = html.escape(s, quote=False)
    for a, b in (('&lt;em&gt;', '<em>'), ('&lt;/em&gt;', '</em>'), ('&lt;br&gt;', '<br>')):
        t = t.replace(a, b)
    return t


def slayt_html(v, s, no, toplam):
    tip = s.get('tip', 'metin')
    if tip == 'kapak':
        ic = '<div class="kapak">'
        if s.get('ust'):
            ic += f'<div class="ustyazi">{satir(s["ust"])}</div>'
        ic += f'<h1>{satir(s["baslik"])}</h1>'
        if s.get('alt'):
            ic += f'<p>{satir(s["alt"])}</p>'
        ic += '<div class="kaydir">Kaydırın →</div></div>'
    elif tip == 'liste':
        ic = f'<div class="metin"><h2>{satir(s["baslik"])}</h2><ul>'
        ic += ''.join(f'<li>{satir(m)}</li>' for m in s['maddeler'])
        ic += '</ul></div>'
    elif tip == 'cta':
        ic = f'<div class="kart metin"><h2>{satir(s["baslik"])}</h2>'
        if s.get('metin'):
            ic += f'<p>{satir(s["metin"])}</p>'
        ic += f'<div class="dugme">{satir(s.get("dugme", "Takip edin: @clickbaitdijital"))}</div></div>'
    else:
        ic = f'<div class="metin"><h2>{satir(s["baslik"])}</h2>'
        for p in s.get('metin', '').split('\n\n'):
            if p.strip():
                ic += f'<p>{satir(p.strip())}</p>'
        ic += '</div>'
    kaynak = ''
    if no == toplam and v.get('kaynak'):
        kaynak = f'<div class="kaynak">{satir(v["kaynak"])}</div>'
    return f"""<!doctype html><html lang="tr"><head><meta charset="utf-8"><style>{CSS % {'f': FONT}}</style></head>
<body><div class="zemin"></div><div class="izgara"></div>
<div class="ust"><div class="marka"><span class="nokta"></span>clickbait</div><div class="etiket">{satir(v.get('etiket', 'YAPAY ZEKA'))}</div></div>
<div class="icerik">{ic}</div>{kaynak}
<div class="altbar"><span>@clickbaitdijital</span><span>{no}/{toplam}</span></div>
</body></html>"""


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    girdi = sys.argv[1]
    v = json.load(open(girdi, encoding='utf-8'))
    hedef = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.abspath(girdi)), 'slaytlar')
    os.makedirs(hedef, exist_ok=True)
    toplam = len(v['slaytlar'])
    with tempfile.TemporaryDirectory() as gecici:
        for i, s in enumerate(v['slaytlar'], 1):
            sayfa = os.path.join(gecici, f'{i}.html')
            open(sayfa, 'w', encoding='utf-8').write(slayt_html(v, s, i, toplam))
            cikti = os.path.join(hedef, f'{i:02d}.png')
            subprocess.run([CHROME, '--headless=new', '--disable-gpu', '--hide-scrollbars',
                            '--allow-file-access-from-files', '--window-size=1080,1350',
                            '--virtual-time-budget=2000', f'--screenshot={cikti}', 'file://' + sayfa],
                           check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            print('slayt:', cikti)


if __name__ == '__main__':
    main()
