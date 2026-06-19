import argparse,asyncio,json,logging,os,platform,signal,socket,struct,time as _time_module,uuid,urllib.request,urllib.parse,requests,threading,traceback,ssl as ssl_module,base64
from _burtc import RTCPeerConnection,RTCSessionDescription,RTCConfiguration,RTCIceServer
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.live import Live
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn, TimeElapsedColumn
from rich import box

console = Console()
logging.basicConfig(level=logging.WARNING)
for name in ["aioice","aiortc","asyncio","pyee","aioice.ice"]:
    logging.getLogger(name).setLevel(logging.CRITICAL)

W = "https://webdav.yandex.ru/burrow-signal"
try:
    from burrow_secrets import YA_LOGIN,YA_PASSWORD
    A = (YA_LOGIN, YA_PASSWORD)
except:
    A = ("", "")
Y = "5.255.211.245"

_quit_flag = False
_cleanup_done = False

CONFIG_DIR = os.path.expanduser("~/.burrow")
CONFIG_FILE = os.path.join(CONFIG_DIR, "config.json")
os.makedirs(CONFIG_DIR, exist_ok=True)

def _load_config():
    if os.path.exists(CONFIG_FILE):
        try: return json.load(open(CONFIG_FILE))
        except: pass
    return {"port":9000,"upstream":"musicclips.videolinks.ru:8443","mode":"client","link_id":""}

def _save_config(cfg):
    with open(CONFIG_FILE,"w") as f: json.dump(cfg,f,indent=2)

def _c():
    global _cleanup_done
    if _cleanup_done: return
    _cleanup_done = True
    for f in ["offer.sdp","answer.sdp"]:
        try: requests.delete(f"{W}/{f}",auth=A)
        except: pass

def _sig_handler(sig,frame):
    global _quit_flag
    if _quit_flag: os._exit(1)
    _quit_flag = True
    _c()
    os._exit(0)

signal.signal(signal.SIGINT,_sig_handler)
signal.signal(signal.SIGTERM,_sig_handler)

def _resolve(host, dns='77.88.8.8'):
    try:
        socket.inet_aton(host)
        return host
    except:
        pass
    try:
        tid = os.urandom(2)
        flags = 0x0100
        header = struct.pack('!HHHHHH', int.from_bytes(tid,'big'), flags, 1, 0, 0, 0)
        qname = b''
        for label in host.split('.'):
            qname += bytes([len(label)]) + label.encode()
        qname += b'\x00'
        question = qname + struct.pack('!HH', 1, 1)
        packet = header + question
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.settimeout(2)
        sock.sendto(packet, (dns, 53))
        data, _ = sock.recvfrom(512)
        sock.close()
        pos = 12
        while pos < len(data) and data[pos] != 0:
            pos += 1 + data[pos]
        pos += 5
        ancount = struct.unpack('!H', data[6:8])[0]
        for _ in range(ancount):
            if pos + 10 > len(data): break
            if data[pos] & 0xc0 == 0xc0:
                pos += 2
            else:
                while data[pos] != 0:
                    pos += 1 + data[pos]
                pos += 1
            rtype, rclass, ttl, rdlength = struct.unpack('!HHIH', data[pos:pos+10])
            pos += 10
            if rtype == 1 and rdlength == 4:
                ip = socket.inet_ntop(socket.AF_INET, data[pos:pos+4])
                return ip
            pos += rdlength
        return host
    except:
        return host

def _g(link_id,progress,task):
    try:
        progress.update(task,description="[cyan]▶ Extracting conference ID[/]")
        l = f"https://telemost.yandex.ru/j/{link_id}"
        h = l.split("j/")[-1]
        progress.advance(task,2)

        progress.update(task,description="[cyan]▶ Requesting connection params[/]")
        e = f"https://cloud-api.yandex.ru/telemost_front/v2/telemost/conferences/https%3A%2F%2Ftelemost.yandex.ru%2Fj%2F{h}/connection?next_gen_media_platform_allowed=false"
        r = urllib.request.Request(e)
        r.add_header("User-Agent","Mozilla/5.0")
        r.add_header("Referer","https://telemost.yandex.ru/")
        r.add_header("Origin","https://telemost.yandex.ru")
        r.add_header("Client-Instance-Id",str(uuid.uuid4()))
        with urllib.request.urlopen(r,timeout=15) as resp:
            c = json.loads(resp.read().decode())
        progress.advance(task,3)

        w = c["client_configuration"]["media_server_url"]
        p = c["peer_id"]
        rid = c["room_id"]
        cr = c["credentials"]
        progress.advance(task,2)

        async def _w():
            import ssl as ssl_mod,base64 as b64
            u = urllib.parse.urlparse(w)
            ctx = ssl_mod.create_default_context()
            rd,wr = await asyncio.open_connection(u.hostname,443,ssl=ctx)
            progress.advance(task,3)

            k = b64.b64encode(os.urandom(16)).decode()
            wr.write(f"GET {u.path or '/'} HTTP/1.1\r\nHost: {u.hostname}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: {k}\r\nSec-WebSocket-Version: 13\r\n\r\n".encode())
            await wr.drain()
            await rd.readuntil(b"\r\n\r\n")
            progress.advance(task,2)

            hh = json.dumps({"uid":str(uuid.uuid4()),"hello":{"participantMeta":{"name":"Гость","role":"SPEAKER"},"participantId":p,"roomId":rid,"serviceName":"telemost","credentials":cr,"capabilitiesOffer":{"offerAnswerMode":["SEPARATE"]},"sdkInfo":{"implementation":"browser","version":"5.15.0","userAgent":"Mozilla/5.0","hwConcurrency":4},"sdkInitializationId":str(uuid.uuid4())}}).encode()
            lh = len(hh)
            hdr = bytearray([0x81])
            if lh<126: hdr.append(0x80|lh)
            elif lh<65536: hdr.append(0x80|126); hdr.extend(lh.to_bytes(2,'big'))
            mk = os.urandom(4)
            ms = bytes(b^mk[i%4] for i,b in enumerate(hh))
            wr.write(bytes(hdr)+mk+ms)
            await wr.drain()
            progress.advance(task,1)

            buf = b""
            while True:
                buf += await rd.read(4096)
                for i in range(len(buf)):
                    if buf[i]==0x81:
                        try:
                            ps = i+2+(4 if buf[i+1]&0x80 else 0)
                            ch = buf[ps:]
                            js = ch.find(b'{')
                            if js>=0:
                                d=0; e=-1
                                for j,c in enumerate(ch[js:],js):
                                    if c==ord('{'): d+=1
                                    elif c==ord('}'): d-=1
                                    if d==0: e=j; break
                                if e>0:
                                    mg = json.loads(ch[js:e+1].decode())
                                    if "serverHello" in mg:
                                        ice = mg["serverHello"]["rtcConfiguration"]["iceServers"]
                                        for s in ice:
                                            for url in s["urls"]:
                                                if url.startswith("turn:") and "transport=tcp" not in url:
                                                    ad = url[5:].split("?")[0]
                                                    ho,po = ad.split(":")
                                                    wr.close()
                                                    progress.update(task,completed=20,description="[green]TURN allocated[/]")
                                                    return ho,int(po),s["username"],s["credential"]
                        except: pass
            wr.close()
            raise Exception("TURN not found")
        loop = asyncio.new_event_loop()
        try: return loop.run_until_complete(_w())
        finally: loop.close()
    except Exception as e:
        progress.update(task,description=f"[red]TURN error: {e}[/]")
        raise

def _u(f,data):
    if _quit_flag: return
    requests.put(f"{W}/{f}",data=data.encode() if isinstance(data,str) else data,auth=A)

def _d(f):
    if _quit_flag: return None
    r = requests.get(f"{W}/{f}",auth=A)
    return r.text if r.status_code==200 else None

def _del(f):
    if _quit_flag: return
    requests.delete(f"{W}/{f}",auth=A)

def _wd(f):
    while not _quit_flag:
        s = _d(f)
        if s: return s
        time.sleep(2)
    raise KeyboardInterrupt()

class _B:
    def __init__(self,link_id,port=9000,server=False,upstream="musicclips.videolinks.ru:8443",allowed_upstreams=None):
        self.link_id=link_id; self.port=port; self.server=server; self.upstream=upstream
        self.allowed_upstreams = allowed_upstreams or []
        self.pct=0; self.bar_color="cyan"
        self.status_lines=[""]*4
        self.log_lines=[]
        self.title="[bold cyan]BURROW VPN[/]\n[dim]WebRTC TURN Tunnel[/]"

    def _make_bar(self):
        width=20
        filled=int(width*self.pct/100)
        bar="█"*filled+"░"*(width-filled)
        return f"[{self.bar_color}]{bar}[/] {self.pct}%"

    def _build_table(self):
        left=Table.grid(expand=False)
        left.add_column(justify="center")
        left.add_row(self.title)
        left.add_row(self._make_bar())
        for line in self.status_lines:
            left.add_row(line)
        left_panel=Panel(left,box=box.ROUNDED,border_style="cyan")

        right=Table.grid(expand=False)
        right.add_column(style="white")
        for l in self.log_lines[-10:]:
            right.add_row(l)
        right_panel=Panel(right,title="Logs",box=box.ROUNDED,border_style="dim cyan")

        outer=Table.grid(expand=False)
        outer.add_column(vertical="top")
        outer.add_column(vertical="top")
        outer.add_row(left_panel,right_panel)
        return outer

    def _update(self,live,pct=None,bar_color=None,status=None,log_msg=None):
        if pct is not None: self.pct=pct
        if bar_color is not None: self.bar_color=bar_color
        if status is not None: self.status_lines=status
        if log_msg is not None: self.log_lines.append(log_msg)
        live.update(self._build_table())

    async def start(self):
        with Live(self._build_table(),console=console,screen=False,refresh_per_second=4) as live:
            while not _quit_flag:
                self.pct=0; self.bar_color="cyan"
                self.status_lines=[""]*4; self.log_lines=[]
                self._update(live,log_msg="[cyan]Establishing secure link…[/]")
                try:
                    progress=Progress(SpinnerColumn(),TextColumn("[progress.description]{task.description}"),
                                      BarColumn(bar_width=40),TaskProgressColumn(),TimeElapsedColumn(),
                                      console=console,expand=False)
                    task=progress.add_task("[cyan]Starting[/]",total=20)
                    self._update(live,status=["[bold]Phase 1/3: TURN Allocation[/]",
                                              "Intercepting telemost credentials…","",""],
                                 log_msg="[cyan]TURN Allocation initiated[/]")
                    h,p,u,pw = await asyncio.get_event_loop().run_in_executor(None,_g,self.link_id,progress,task)
                    self._update(live,pct=100,
                                 status=[f"[green]▸ TURN {h}:{p}[/]",f"[dim]User: {u[:8]}…[/]","",""],
                                 log_msg=f"[green]TURN relay {h}:{p}[/]")

                    self._update(live,pct=30,
                                 status=[f"[cyan]turn:{Y}:{p}?transport=udp[/]",f"[dim]Username: {u[:8]}…[/]",
                                         "Forging PeerConnection…",""],
                                 log_msg="[cyan]Configuring ICE transport[/]")
                    ice=[RTCIceServer(urls=[f"turn:{Y}:{p}?transport=udp"],username=u,credential=pw)]
                    pc=RTCPeerConnection(configuration=RTCConfiguration(iceServers=ice))
                    self._update(live,pct=60,
                                 status=["","","[green]PeerConnection ready[/]",""],
                                 log_msg="[green]ICE agent activated[/]")
                    await asyncio.sleep(0.2)

                    if _quit_flag: break

                    self._update(live,pct=60,
                                 status=["[bold]Phase 3/3: Signaling[/]","Exchanging SDP via WebDAV","",""],
                                 log_msg="[cyan]Phase 3: Initiating handshake[/]")
                    if self.server:
                        await self._run_server(pc,live)
                    else:
                        await self._run_client(pc,live)

                    if _quit_flag: break
                    self._update(live,pct=100,bar_color="green",
                                 status=["[green]🚀 TUNNEL ACTIVE[/]","","",""],
                                 log_msg="[green]Tunnel established successfully[/]")
                    while pc.connectionState!="closed" and pc.connectionState!="failed" and not _quit_flag:
                        await asyncio.sleep(1)
                    if _quit_flag: break
                    self._update(live,pct=0,bar_color="yellow",
                                 status=["[yellow]Connection lost[/]","","",""],
                                 log_msg="[yellow]Tunnel collapsed, reconnecting…[/]")
                    await asyncio.sleep(2)
                except KeyboardInterrupt:
                    break
                except Exception as e:
                    self._update(live,pct=0,bar_color="red",
                                 status=[f"[red]✖ Error: {e}[/]","","",""],
                                 log_msg=f"[red]Fatal: {e}[/]")
                    traceback.print_exc()
                    await asyncio.sleep(5)
            _c()

    async def _recv_string(self, ch):
        future = asyncio.get_event_loop().create_future()
        def on_message(msg):
            if not future.done():
                future.set_result(msg.decode(errors='ignore'))
        ch.on("message", on_message)
        try:
            return await future
        finally:
            pass

    async def _run_server(self,pc,live):
        try:
            ch=pc.createDataChannel("b")
            conn=asyncio.Event()
            self._update(live,status=["▶ Initializing tunnel channel","","",""],
                         log_msg="[cyan]Data channel 'b' created[/]")
            @ch.on("open")
            def _on():
                self._update(live,status=["","[green]Channel opened[/]","",""],
                             log_msg="[green]Data channel active[/]")
                conn.set()

            async def _px():
                try:
                    await conn.wait()
                    try:
                        request = await asyncio.wait_for(self._recv_string(ch), timeout=10)
                        if request.startswith("UPSTREAM:"):
                            req_upstream = request.split(":",1)[1].strip()
                            self._update(live, log_msg=f"[cyan]Client requests upstream: {req_upstream}[/]")
                            if self.allowed_upstreams and req_upstream not in self.allowed_upstreams:
                                ch.send("DENIED".encode())
                                self._update(live, log_msg=f"[red]Upstream {req_upstream} not allowed[/]")
                                return
                            self.upstream = req_upstream
                            ch.send("OK".encode())
                            self._update(live, log_msg=f"[green]Upstream accepted: {req_upstream}[/]")
                        else:
                            ch.send("OK".encode())
                    except asyncio.TimeoutError:
                        pass

                    host, port = self.upstream.split(":")
                    port = int(port)
                    if not host.replace('.','').isdigit():
                        loop = asyncio.get_event_loop()
                        resolved_ip = await loop.run_in_executor(None, _resolve, host)
                        self._update(live, log_msg=f"[cyan]Resolved {host} → {resolved_ip} (Yandex DNS)[/]")
                        host = resolved_ip
                    tg = (host, port)

                    self._update(live,log_msg=f"[cyan]Upstream {host}:{port}[/]")
                    us=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
                    us.connect(tg); us.setblocking(False)
                    lp=asyncio.get_event_loop()
                    @ch.on("message")
                    async def _om(msg):
                        if isinstance(msg,bytes):
                            if msg == b'PING':
                                try: ch.send(b'PONG')
                                except: pass
                                return
                            try: await lp.sock_sendall(us,msg)
                            except: pass
                    while ch.readyState=="open" and not _quit_flag:
                        try:
                            d=await lp.sock_recv(us,2048)
                            if ch.readyState=="open" and not _quit_flag:
                                ch.send(d)
                        except: pass
                except Exception as e:
                    self._update(live,log_msg=f"[red]Proxy error: {e}[/]")

            asyncio.ensure_future(_px())

            self._update(live,pct=70,status=["","","Assembling SDP offer",""],
                         log_msg="[cyan]Initializing tunnel connection…[/]")
            offer=await pc.createOffer(); await pc.setLocalDescription(offer)
            self._update(live,pct=80,status=["","","","Uploading offer…"],
                         log_msg="[cyan]Offer SDP uploaded to WebDAV[/]")
            _u("offer.sdp",pc.localDescription.sdp)
            self._update(live,pct=85,bar_color="yellow",
                         status=["","","","[yellow]Awaiting answer…[/]"],
                         log_msg="[yellow]Waiting for remote answer…[/]")
            ans=await asyncio.get_event_loop().run_in_executor(None,_wd,"answer.sdp")
            self._update(live,pct=90,bar_color="cyan",
                         status=["","","","[green]Answer received[/]"],
                         log_msg="[green]Answer SDP downloaded[/]")
            await pc.setRemoteDescription(RTCSessionDescription(sdp=ans,type="answer"))
            _del("answer.sdp")
            await asyncio.wait_for(conn.wait(),timeout=30)
            self._update(live,pct=100,bar_color="green",
                         status=[f"[green]▶ Relaying {self.upstream}[/]","Tunnel active","",""],
                         log_msg="[green]Server tunnel operational[/]")
            while ch.readyState=="open" and not _quit_flag:
                await asyncio.sleep(1)
        except Exception as e:
            self._update(live,log_msg=f"[red]Server error: {e}[/]")

    async def _run_client(self,pc,live):
        conn=asyncio.Event()
        async def _px(ch):
            try:
                if self.upstream and self.upstream != "musicclips.videolinks.ru:8443":
                    msg = f"UPSTREAM:{self.upstream}"
                    ch.send(msg.encode())
                    self._update(live, log_msg=f"[cyan]Requesting upstream: {self.upstream}[/]")
                    resp = await asyncio.wait_for(self._recv_string(ch), timeout=10)
                    if resp == "DENIED":
                        self._update(live, log_msg=f"[red]Server denied upstream {self.upstream}[/]")
                        return
                    self._update(live, log_msg="[green]Server accepted upstream[/]")
            except asyncio.TimeoutError:
                self._update(live, log_msg="[dim]No upstream response, continuing[/]")
            except Exception as e:
                self._update(live, log_msg=f"[red]Upstream request error: {e}[/]")
                return

            vs=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
            vs.bind(('127.0.0.1',self.port))
            vs.setblocking(True); vs.settimeout(0.5)
            self._update(live,log_msg=f"[cyan]Bound 127.0.0.1:{self.port}[/]")
            queue=asyncio.Queue()
            last_addr=None
            lp=asyncio.get_event_loop()

            last_pong = _time_module.time()
            ping_task = None

            def recv_thread():
                nonlocal last_addr
                while not _quit_flag:
                    try:
                        d,addr=vs.recvfrom(2048)
                        last_addr=addr
                        asyncio.run_coroutine_threadsafe(queue.put((d,addr)),lp)
                    except socket.timeout: continue
                    except ConnectionResetError: continue
            threading.Thread(target=recv_thread,daemon=True).start()

            @ch.on("message")
            async def _om(msg):
                nonlocal last_pong
                if isinstance(msg,bytes):
                    if msg == b'PONG':
                        last_pong = _time_module.time()
                        return
                    if last_addr:
                        try: vs.sendto(msg,last_addr)
                        except: pass

            async def ping_loop():
                nonlocal last_pong
                while ch.readyState == "open" and not _quit_flag:
                    await asyncio.sleep(5)
                    if ch.readyState == "open":
                        try: ch.send(b'PING')
                        except: break
                    if _time_module.time() - last_pong > 15:
                        self._update(live, log_msg="[red]⏰ Server timeout — switching to next instance...[/]")
                        break

            ping_task = asyncio.ensure_future(ping_loop())

            while ch.readyState=="open" and not _quit_flag:
                try:
                    d,addr=await asyncio.wait_for(queue.get(),timeout=1)
                    if ch.readyState=="open" and not _quit_flag:
                        ch.send(d)
                except asyncio.TimeoutError: pass
                except: pass
                if ping_task and ping_task.done():
                    break

            if ping_task and not ping_task.done():
                ping_task.cancel()
            try: _del("answer.sdp")
            except: pass

        @pc.on("datachannel")
        def _odc(ch):
            self._update(live,log_msg="[green]DataChannel received[/]")
            asyncio.ensure_future(_px(ch))
            conn.set()

        self._update(live,pct=70,status=["","","Polling for remote offer…",""],
                     log_msg="[cyan]Awaiting offer.sdp from server[/]")
        self._update(live,pct=75,bar_color="yellow",
                     status=["","","","[yellow]Scanning WebDAV…[/]"],
                     log_msg="[yellow]Polling for offer.sdp…[/]")
        of=await asyncio.get_event_loop().run_in_executor(None,_wd,"offer.sdp")
        self._update(live,pct=80,bar_color="cyan",
                     status=["","","","[green]Offer downloaded[/]"],
                     log_msg="[green]Offer received[/]")
        await pc.setRemoteDescription(RTCSessionDescription(sdp=of,type="offer"))
        _del("offer.sdp")
        ans=await pc.createAnswer(); await pc.setLocalDescription(ans)
        self._update(live,pct=90,status=["","","","Uploading answer…"],
                     log_msg="[cyan]Answer SDP uploaded[/]")
        _u("answer.sdp",ans.sdp)
        await asyncio.wait_for(conn.wait(),timeout=30)
        self._update(live,pct=100,bar_color="green",
                     status=[f"[green]▶ :{self.port} active[/]","Tunnel ready","",""],
                     log_msg="[green]Client tunnel established[/]")
        while pc.connectionState!="closed" and not _quit_flag:
            await asyncio.sleep(1)

if __name__=="__main__":
    config=_load_config()
    p=argparse.ArgumentParser()
    p.add_argument("-s",action="store_true",help="Server mode")
    p.add_argument("--port",type=int,default=config.get("port",9000))
    p.add_argument("--upstream",default=config.get("upstream","musicclips.videolinks.ru:8443"),
                   help="Upstream for server (or desired upstream for client)")
    p.add_argument("--allowed",default="",help="Comma-separated list of allowed upstreams (server only)")
    p.add_argument("link_id",nargs="?",default=config.get("link_id",""))
    a=p.parse_args()

    allowed = [x.strip() for x in a.allowed.split(",") if x.strip()] if a.s else []
    config["port"]=a.port
    config["upstream"]=a.upstream
    config["link_id"]=a.link_id
    config["mode"]="server" if a.s else "client"
    _save_config(config)

    if not a.link_id:
        console.print("[red]Link ID required[/]")
        exit(1)

    b=_B(a.link_id,a.port,a.s,a.upstream,allowed)
    try: asyncio.run(b.start())
    except KeyboardInterrupt: pass