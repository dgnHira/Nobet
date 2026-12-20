"""streamlit run app.py  |  python app.py --local"""
import argparse
import sys
from pathlib import Path
import dashboard

# Streamlit can keep the previous dashboard module during a live update.
if getattr(dashboard, "ARCHIVE_SCHEMA", 0) < 2:
    from importlib import reload
    reload(dashboard)
from dashboard import DEFAULT, encode, library, simulate

UI=Path(__file__).parent.resolve()/"ui"


def streamlit_app():
    import streamlit as st
    import streamlit.components.v1 as components
    st.set_page_config(page_title="NÖBET · TEAM404",page_icon="🌲",layout="wide",
                       initial_sidebar_state="collapsed")
    st.markdown("""<style>
    .stApp,body{background:#101E1A} header[data-testid="stHeader"],footer{display:none}
    .block-container,[data-testid="stMainBlockContainer"]{max-width:none!important;padding:0!important}
    [data-testid="stVerticalBlock"]{gap:0}iframe{display:block;border:0}
    </style>""",unsafe_allow_html=True)
    panel=components.declare_component("nobet_panel",path=str(UI))
    if "flight" not in st.session_state:
        st.session_state.flight={"id":"initial","result":simulate(DEFAULT)}
    answer=st.session_state.flight
    request=panel(dataset=library(),flight=answer,key="nobet",default=None)
    if isinstance(request,dict) and request.get("id") and request["id"]!=answer["id"]:
        try:
            result=simulate(request["params"])
            st.session_state.flight={"id":request["id"],"result":result}
        except Exception as ex:
            st.session_state.flight={"id":request["id"],"error":str(ex),
                                     "result":answer["result"]}
        st.rerun()


def local(port):
    from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
    import gzip,json
    class Handler(BaseHTTPRequestHandler):
        def send(self,body,typ="application/json",code=200):
            self.send_response(code)
            self.send_header("Content-Type",typ+"; charset=utf-8")
            if len(body)>10000 and "gzip" in self.headers.get("Accept-Encoding",""):
                body=gzip.compress(body,compresslevel=2)
                self.send_header("Content-Encoding","gzip")
            self.send_header("Content-Length",str(len(body)))
            self.send_header("Cache-Control","no-store")
            self.end_headers()
            self.wfile.write(body)
        def do_GET(self):
            path=self.path.split("?")[0]
            if path=="/data":
                return self.send(encode(dict(dataset=library(),flight={"id":"initial","result":simulate(DEFAULT)})).encode())
            files={"/":("index.html","text/html"),"/app.js":("app.js","text/javascript"),
                   "/style.css":("style.css","text/css")}
            if path not in files:
                return self.send_error(404)
            name,typ=files[path]
            self.send((UI/name).read_bytes(),typ)
        def do_POST(self):
            if self.path!="/run" or self.headers.get_content_type()!="application/json":
                return self.send_error(400)
            try:
                length=int(self.headers["Content-Length"])
                if not 0<length<=4096:
                    return self.send_error(413)
                req=json.loads(self.rfile.read(length))
                self.send(encode(dict(id=req["id"],result=simulate(req["params"]))).encode())
            except (ValueError,KeyError,TypeError,RuntimeError,AssertionError) as ex:
                self.send(encode(dict(error=str(ex))).encode(),code=400)
    with ThreadingHTTPServer(("127.0.0.1",port),Handler) as server:
        print(f"NÖBET  http://127.0.0.1:{port}",flush=True)
        server.serve_forever()


if __name__=="__main__":
    if "--local" in sys.argv:
        parser=argparse.ArgumentParser()
        parser.add_argument("--local",action="store_true")
        parser.add_argument("--port",type=int,default=8502)
        local(parser.parse_args().port)
    else:
        streamlit_app()
