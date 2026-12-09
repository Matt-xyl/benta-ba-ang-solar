"""Optional offline browser proof for the local companion using desktop Chromium CDP."""
import argparse,base64,json,subprocess,tempfile,time,urllib.request
from pathlib import Path
from websocket import create_connection

BOX=r"""({
 width: innerWidth,
 scroll: document.documentElement.scrollWidth,
 viewport: visualViewport.width,
 broken: [...document.querySelectorAll('img')].filter(i=>!i.complete||i.naturalWidth===0).length,
 chapterCount: document.querySelectorAll('article>section').length,
 tableOverflow: [...document.querySelectorAll('table')].filter(i=>i.offsetWidth>i.parentElement.offsetWidth).length,
 title: document.title
})"""

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('html',type=Path);ap.add_argument('proof_out',type=Path)
    ap.add_argument('--binary',type=Path,required=True);a=ap.parse_args()
    a.proof_out.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(prefix='solar-browser-profile-') as profile:
        p=subprocess.Popen([str(a.binary),'--headless=new','--disable-gpu','--no-first-run',
        '--remote-debugging-port=0','--remote-allow-origins=*','--user-data-dir='+profile,'about:blank'],
        stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        try:
            marker=Path(profile)/'DevToolsActivePort'
            for _ in range(100):
                if marker.exists():break
                time.sleep(.1)
            port=marker.read_text().splitlines()[0]
            tabs=json.load(urllib.request.urlopen('http://127.0.0.1:'+port+'/json/list'))
            ws=create_connection(next(t['webSocketDebuggerUrl'] for t in tabs if t['type']=='page'),timeout=18)
            inc=0
            def command(method,params={}):
                nonlocal inc
                inc+=1
                ws.send(json.dumps({'id':inc,'method':method,'params':params}))
                while True:
                    result=json.loads(ws.recv())
                    if result.get('id')==inc:
                        if 'error' in result:raise RuntimeError(str(result['error']))
                        return result['result']
            command('Page.navigate',{'url':a.html.resolve().as_uri()})
            for tag,w,h,mobile in [('desktop',1280,1000,False),('mobile',393,852,True)]:
                command('Emulation.setDeviceMetricsOverride',{'width':w,'height':h,'deviceScaleFactor':1,'mobile':mobile})
                for _ in range(100):
                    result=command('Runtime.evaluate',{'expression':BOX,'returnByValue':True})['result'].get('value',{})
                    if result.get('chapterCount',0)>=5 and result.get('width')==w and result.get('broken')==0:break
                    time.sleep(.1)
                else:raise AssertionError((tag,result))
                assert result['scroll']<=w,(tag,result)
                def shot(n):
                    s=command('Page.captureScreenshot',{'format':'png','fromSurface':True})['data']
                    (a.proof_out/(n+'.png')).write_bytes(base64.b64decode(s))
                command('Runtime.evaluate',{'expression':'scrollTo(0,0)'})
                shot(tag)
                if tag=='mobile':
                    command('Runtime.evaluate',{'expression':"document.querySelector('#tariffs').scrollIntoView({behavior:'instant'})"})
                    shot(tag+'-tariffs')
                print(tag,result)
            ws.close()
        finally:
            p.terminate()
            p.wait(timeout=15)
if __name__=='__main__':main()
