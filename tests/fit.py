# python3 tests/fit.py — 帳票の文字が枠からはみ出さないかを実ブラウザ（Chrome）で確認
import pathlib, sys
from playwright.sync_api import sync_playwright
root = pathlib.Path(__file__).resolve().parent.parent
LONG = "交通費・ガソリン代（OCS〜宜野湾コンベンションセンター往復）追加の説明文をさらに長く"
CHECK = r"""(d)=>{
  const host=document.createElement('div'); host.style.cssText='position:fixed;left:0;top:0';
  host.innerHTML=renderSheet(d); document.body.appendChild(host);
  if(typeof fitSheet==='function') fitSheet(host.firstChild);
  const bad=[];
  host.querySelectorAll('#sheet .a').forEach(el=>{
    if(!el.style.width||el.style.whiteSpace==='pre-wrap'||!el.textContent) return;
    const r=document.createRange(); r.selectNodeContents(el);
    const t=r.getBoundingClientRect(), sr=host.firstChild.getBoundingClientRect(), b={left:sr.left+el.offsetLeft,right:sr.left+el.offsetLeft+el.offsetWidth,width:el.offsetWidth};
    if(t.left<b.left-1||t.right>b.right+1) bad.push(el.textContent.slice(0,30)+' '+Math.round(t.width)+'>'+Math.round(b.width));
  });
  host.remove(); return bad;
}"""
def doc(t, layout="detail"):
    return {"type":t,"layout":layout,"client":"株式会社とても長い名前のお客様サンプル商事 那覇支店","honor":"御中","contact":"山田太郎右衛門左衛門",
      "no":"I2611-004-12","date":"2026-11-29","due":"2026-12-29","subject":"アスティーダ 酒屋ブース出店補助代と追加の長い件名です",
      "taxRate":"10","rounding":"floor","validText":"御見積後1カ月（ただし資材価格の変動により変更あり）",
      "items":[{"date":"2026-11-26","desc":LONG,"qty":"8","unit":"時間（延長含む）","price":"1500"},
               {"date":"","desc":"短い","qty":"1","unit":"式","price":"99999999"}]}
fails=0
with sync_playwright() as p:
    b=p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox"])
    pg=b.new_page(); pg.goto((root/"index.html").as_uri()); pg.wait_for_timeout(800)
    pg.evaluate("""()=>{ Object.assign(settings,{company:'株式会社オーシーエスクリーンサービス沖縄',rep:'新垣 亮',zip:'901-0242',
      addr1:'沖縄県豊見城市高安887-1 とても長い番地の続き',addr2:'サウス・ダ・ジュールB2 号室 長い建物名',tel:'080-3909-1914',
      email:'very.long.mail.address@arakaki.example.jp',bank:'琉球銀行　豊見城支店 長い支店名の続き',bankType:'普通',bankNo:'733526',bankName:'アラカキ リョウ アラカキ リョウ'}); }""")
    for t,l in [("invoice","detail"),("estimate","detail"),("receipt","detail"),("receipt","simple")]:
        bad=pg.evaluate(CHECK, doc(t,l))
        print(("ok   " if not bad else "FAIL ")+t+"/"+l+("" if not bad else "\n     "+"\n     ".join(bad)))
        fails+=bool(bad)
    # 短い文字は縮めない
    same=pg.evaluate("""()=>{ const h=document.createElement('div'); h.innerHTML='<div id="sheet"><div class="a" style="left:0;top:0;width:200px">短い</div></div>';
      document.body.appendChild(h); fitSheet(h.firstChild); const e=h.querySelector('.a'); const r=e.style.fontSize+"|"+e.style.letterSpacing; h.remove(); return r; }""") if pg.evaluate("typeof fitSheet")=="function" else "nofn"
    print(("ok   " if same=="|" else "FAIL ")+"短い文字はそのまま "+same); fails+=same!="|"
    b.close()
print("fail",fails); sys.exit(1 if fails else 0)
