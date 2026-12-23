"""
Opens examples/does-it-add-up.html in a headless browser and works every row.

    python tests/adds_up/page_test.py [browser]

The slider must reach the printed difference on each row that can add up and on no other, and past
what rounding allows it must reach the rest too. The page must print the same verdicts as the tool.
"""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

PAGE = Path(__file__).resolve().parents[2] / "examples" / "does-it-add-up.html"
BROWSERS = ("google-chrome", "chromium", "chrome", "msedge",
            "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
SCRIPT = """
{const out=[],inp=$('s0'),must=(ok,what)=>{if(!ok)out.push(what)},key=r=>[r.t,r.e,r.a,r.d].join(' ');
const sweep=()=>{for(let i=0;i<=4000;i++){inp.value=+inp.min+(inp.max-inp.min)*i/4000;moved=1;draw();
 const c=+$('you').dataset.x;if(!(c>=20&&c<=680))out.push('marker off '+key(cur));
 if($('say').textContent.includes('which prints'))return true}return false};
must(document.querySelectorAll('#pick .row').length===2,'two rows to pick from');
must($('after').hidden,'the answer is hidden first');
document.querySelectorAll('#pick .row')[1].click();
must(!$('after').hidden&&$('res').textContent.startsWith('Yes'),'the right pick');
must(cur===A&&A.ok&&!B.ok,'the two opening rows');
$('next').click();must(cur===B&&!$('all').hidden,'the other row, then the rest');
must($('lists').querySelectorAll('.t').length===5&&$('lists2').querySelectorAll('.t').length===27,'5 and 27');
ROWS.forEach(r=>{load(r);must(sweep()===r.ok,'reach '+key(r));
 if(!r.ok){load(r);inp.value=1;moved=1;draw();must(!$('far').hidden,'no way past '+key(r));$('far').click();must(sweep(),'past '+key(r))}});
const own=(a,b,c)=>{$('x0').value=a;$('x1').value=b;$('x2').value=c;$('x0').oninput();return $('xs').textContent};
must(own('48','50','5').includes('can add up'),'own 1');must(own('1,000','1,100','10').includes('can add up'),'own 2');
must(own('.5','.6','20').includes('can add up'),'own, no leading zero');must(own('.','3','100').includes('Type three'),'own, a bare point');
must(own('1,5','3','100').includes('Type three'),'own 3');must(own('100','90','10').endsWith('can’t.'),'own 4');
document.title=out.length?'FAIL '+out.join('; '):'PASS';document.body.innerHTML='';}
"""


def main():
    names = sys.argv[1:] or BROWSERS
    browser = next((b for b in (shutil.which(n) for n in names) if b), None)
    if browser is None:
        raise SystemExit("FAIL no browser found; name one")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        copy = Path(folder) / "page.html"
        html = PAGE.read_text(encoding="utf-8")
        copy.write_text(html.replace("</body>", f"<script>{SCRIPT}</script></body>"), encoding="utf-8")
        done = subprocess.run([browser, "--headless", "--disable-gpu", f"--user-data-dir={folder}/profile",
                               "--virtual-time-budget=60000", "--dump-dom", copy.as_uri()],
                              capture_output=True, text=True, encoding="utf-8", timeout=170, check=False)
    title = done.stdout.partition("<title>")[2].partition("</title>")[0]
    print(title or f"FAIL the browser gave no page: {done.stderr[-500:]}")
    return title != "PASS"


if __name__ == "__main__":
    sys.exit(main())
