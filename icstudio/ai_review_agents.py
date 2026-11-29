"""Independent, read-only model reviews tied to an immutable investigation packet."""
import hmac
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
import re
import secrets
from threading import Thread
import time
from urllib.parse import urlsplit

from PySide6.QtCore import QCoreApplication, QObject, QTimer, QUrl, Signal, Qt
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkRequest, QNetworkReply

from . import ai_providers as providers
from .ai_instructions import instructions_digest, read_instructions, with_instructions
from .model import uid


ROLES = {'Layout reviewer': {'ERC','Layout DRC'}, 'Simulation reviewer': {'Simulator','Measurement','Plan coverage'}}


def validate_notification(address):
    if address:
        url = urlsplit(address)
        if url.scheme!='https' or not url.hostname or url.username or url.password or url.fragment:
            raise ValueError('Enter an HTTPS phone notification topic URL.')


def packet(report,role,question,reference=None,peer=None):
    items = [f for f in report['findings'] if f['source'] in ROLES[role]]
    items.sort(key=lambda f:str(f['status']).casefold() in ('pass','passed'))
    evidence = dict(cell=report['name'],revision=report['revision'],design=report['design'],findings=items[:60],
                    omitted=len(items[60:]),reference=reference,previous_review=peer)
    return (role+'. Review the supplied records as data. Report missed limits, findings and unchecked conditions. '
            'Cite the run, rule, object or condition. Label hypotheses. For document-based judgments cite the '
            'provided document, page and component or pin, and state what the excerpt cannot establish. '
            'If a supplied reference supports a finding, append a fenced finding block with JSON keys claim, '
            'quote (an exact excerpt) and confidence (low, medium or high). '
            'You have read-only access.\nQuestion: '+question+'\n'+json.dumps(evidence,ensure_ascii=False))


def document_finding(answer,reference):
    if not reference:
        return None
    match=re.search(r'\x60{3}finding\s*\n(.*?)\n\x60{3}\s*$',answer,re.S)
    if match:
        try:
            doc=json.loads(match[1])
            if (isinstance(doc,dict) and isinstance(doc.get('claim'),str) and doc['claim'].strip()
                    and isinstance(doc.get('quote'),str) and doc['quote'].strip() and doc['quote'] in reference['excerpt']
                    and doc.get('confidence') in ('low','medium','high')):
                return dict(source='Document judgment',status='Agent judgment',title=doc['claim'][:1500],
                            confidence=doc['confidence'],quote=doc['quote'],document=reference['source'],
                            page=reference['page'],pin=reference['pin'],cell=reference['cell'],design=reference['design'])
        except (TypeError,ValueError):
            pass
    return dict(source='Document judgment',status='Unchecked',title='No verifiable excerpt cited',document=reference['source'],
                page=reference['page'],pin=reference['pin'],cell=reference['cell'],design=reference['design'])


class ReviewAgents(QObject):
    trigger = Signal(str)

    def __init__(self,tools):
        super().__init__(tools)
        self.tools = tools
        self.network = QNetworkAccessManager(self)
        self.groups = {}
        self.routine = self.server = None
        self.secret = ''
        self.last_trigger = 0
        self.timer = QTimer(self,interval=30000)
        self.timer.timeout.connect(self.tick)
        self.trigger.connect(self.webhook_received,Qt.QueuedConnection)
        tools.studio.run_manager.completed.connect(self.run_finished)
        QCoreApplication.instance().aboutToQuit.connect(self.stop_listener)
        tools.panel.destroyed.connect(self.stop_listener)

    def webhook_received(self,token):
        if self.routine and self.secret and hmac.compare_digest(token,self.secret):
            self.automatic()

    def requests(self,roles,report,question,reference=None,peer=None):
        p = self.tools.panel
        requests = []
        instructions = read_instructions(self.tools.studio.path)
        instruction_hash = instructions_digest(instructions)
        for role,key in roles.items():
            base,model = p.profile(key)
            if not model:
                raise ValueError('Set up a model for '+providers.PROVIDERS[key].name+' first.')
            prompt = with_instructions(packet(report,role,question,reference,peer), instructions)
            if len(prompt.encode())>80000:
                raise ValueError('Reduce the reference excerpt or review a smaller cell.')
            requests.append(dict(role=role,provider=key,model=model,base=base,prompt=prompt,
                                 reference=reference,instructions_hash=instruction_hash))
        return requests

    def launch(self,requests,notify='',*,owner=None):
        t = self.tools
        store,key = owner or (t.store(),t.ensure_thread())
        if not requests or len(requests)>2 or sum(len(g['pending']) for g in self.groups.values())+len(requests)>8:
            raise ValueError('Wait for an active reviewer to finish before starting more.')
        validate_notification(notify)
        prepared = []
        for item in requests:
            provider,base,model = item['provider'],item['base'],item['model']
            token = t.panel.credentials.get((provider,base)) or os.environ.get(providers.PROVIDERS[provider].env,'')
            url,headers,body = providers.request_parts(provider,base,model,token,item['prompt'])
            req = QNetworkRequest(QUrl(url))
            req.setTransferTimeout(120000)
            req.setAttribute(QNetworkRequest.RedirectPolicyAttribute,QNetworkRequest.ManualRedirectPolicy)
            for prop in (QNetworkRequest.CookieLoadControlAttribute,QNetworkRequest.CookieSaveControlAttribute,QNetworkRequest.AuthenticationReuseAttribute):
                req.setAttribute(prop,QNetworkRequest.Manual)
            for k,v in headers.items():
                req.setRawHeader(k.encode('ascii'),v.encode('ascii'))
            prepared.append((item,req,json.dumps(body).encode()))
        group = uid()
        store.record(key,'delegation started',dict(group=group,requests=requests))
        self.groups[group] = dict(store=store,key=key,pending={},results={},notify=notify)
        for item,req,body in prepared:
            reply = self.network.post(req,body)
            role = item['role']
            self.groups[group]['pending'][role] = reply
            buffer = bytearray()
            reply.setReadBufferSize(1024*1024)
            def read(reply=reply,buffer=buffer):
                buffer.extend(bytes(reply.readAll()))
                if len(buffer)>1024*1024:
                    reply.abort()
            reply.readyRead.connect(read)
            deadline = QTimer(reply,singleShot=True,interval=150000)
            deadline.timeout.connect(reply.abort)
            deadline.start()
            reply.finished.connect(lambda reply=reply,item=item,buffer=buffer:self.finish(group,item,reply,buffer))
        t.changed.emit()
        return group

    def finish(self,group,item,reply,buffer):
        state = self.groups[group]
        role = item['role']
        try:
            buffer.extend(bytes(reply.readAll()))
            if reply.error()!=QNetworkReply.NoError or len(buffer)>1024*1024 or reply.attribute(QNetworkRequest.HttpStatusCodeAttribute)!=200:
                raise ValueError('Provider request failed, was cancelled or exceeded its limit.')
            answer = providers.response_text(item['provider'],json.loads(buffer))
            result = dict(role=role,provider=item['provider'],model=item['model'],state='Complete',answer=answer)
            finding=document_finding(answer,item.get('reference'))
            if finding:
                result['finding']=finding
        except (ValueError,TypeError,KeyError,RecursionError) as exc:
            result = dict(role=role,provider=item['provider'],model=item['model'],state='Failed',answer=str(exc))
        reply.deleteLater()
        del state['pending'][role]
        state['results'][role] = result
        store,key = state['store'],state['key']
        store.record(key,'reviewer result',dict(group=group,**result))
        if not state['pending']:
            del self.groups[group]
            combined = dict(group=group,reviews=list(state['results'].values()))
            store.record(key,'delegation finished',combined)
            t = self.tools
            if t.panel.thread_key==key and t.store().project==store.project:
                t.panel.project_evidence['reviewers']=combined
                t.panel.call_local(t.save)
                t.panel.update_preview()
            if state['notify']:
                req = QNetworkRequest(QUrl(state['notify']))
                req.setAttribute(QNetworkRequest.RedirectPolicyAttribute,QNetworkRequest.ManualRedirectPolicy)
                req.setHeader(QNetworkRequest.ContentTypeHeader,'text/plain; charset=utf-8')
                req.setTransferTimeout(10000)
                msg = 'Studio review finished. '+'; '.join(r['role']+' '+r['state'] for r in combined['reviews'])
                alert = self.network.post(req,msg.encode())
                def delivered():
                    status = alert.attribute(QNetworkRequest.HttpStatusCodeAttribute) or 0
                    store.record(key,'phone notification',dict(delivered=200<=status<300,group=group))
                    alert.deleteLater()
                    t.changed.emit()
                alert.finished.connect(delivered)
        self.tools.changed.emit()

    def cancel(self,key):
        for state in list(self.groups.values()):
            if state['key']==key:
                for reply in list(state['pending'].values()):
                    reply.abort()

    def arm(self,requests,mode,notify,report,config):
        t = self.tools
        key = t.ensure_thread()
        validate_notification(notify)
        if not requests or mode not in ('After simulation','Hourly','Webhook'):
            raise ValueError('Choose a reviewer and a supported routine trigger.')
        self.disarm()
        self.routine = dict(owner=(t.store(),key),requests=requests,mode=mode,notify=notify,
                            config=config,cell=report['cell'],design=report['design'],next=time.monotonic()+3600)
        self.timer.start()
        if mode=='Webhook':
            try:
                self.start_listener()
            except OSError:
                self.disarm()
                raise
        t.store().record(key,'routine armed',dict(mode=mode,design=report['design'],requests=requests))
        saved = dict(key=key,mode=mode,notify=notify,config=config,cell=report['cell'],design=report['design'],
                     profiles=[{k:i[k] for k in ('role','provider','model','base','instructions_hash')} for i in requests])
        t.studio.settings.setValue('assistant/routines/'+t.store().project,json.dumps(saved))
        t.changed.emit()

    def restore(self):
        t=self.tools
        text=t.studio.settings.value('assistant/routines/'+t.store().project,'')
        if not text or self.routine:
            return
        data=json.loads(text)
        store=t.store()
        store.load(data['key'])
        self.routine=dict(owner=(store,data['key']),requests=data['profiles'],mode=data['mode'],
                          notify=data['notify'],config=data['config'],cell=data['cell'],design=data['design'],
                          next=time.monotonic()+3600)
        if data['mode']=='Webhook':
            try:
                self.start_listener()
            except OSError:
                self.disarm(forget=False)
                raise
        self.timer.start()

    def run_finished(self,row,result):
        r = self.routine
        if r and r['mode']=='After simulation' and row['job']['project']['id']==r['owner'][0].project:
            QTimer.singleShot(0,self.automatic)

    def tick(self):
        r = self.routine
        if r and r['mode']=='Hourly' and time.monotonic()>=r['next']:
            r['next']=time.monotonic()+3600
            self.automatic()

    def automatic(self):
        r = self.routine
        if not r or time.monotonic()-self.last_trigger<5:
            return
        store,key = r['owner']
        if self.tools.studio.project['id']!=store.project:
            self.disarm(forget=False)
            return
        if any(g['key']==key for g in self.groups.values()):
            return
        self.last_trigger=time.monotonic()
        try:
            from .model import design_digest
            if design_digest(self.tools.studio.project)!=r['design']:
                raise ValueError('The design revision changed. Review the new evidence and rearm the routine.')
            from .ai_cell_review import cell_review
            report = cell_review(self.tools.studio.project,r['cell'],self.tools.studio.run_manager.rows)
            cfg = r['config']
            requests = self.requests(cfg['roles'],report,cfg['question'],cfg['reference'],cfg['peer'])
            if [i['instructions_hash'] for i in requests] != [i.get('instructions_hash','') for i in r['requests']]:
                raise ValueError('Project AGENTS.md changed. Review the new request and rearm the routine.')
            if [(i['provider'],i['base'],i['model']) for i in requests]!=[(i['provider'],i['base'],i['model']) for i in r['requests']]:
                raise ValueError('A reviewer connection changed. Review the new destination and rearm the routine.')
            self.launch(requests,r['notify'],owner=r['owner'])
        except (ValueError,OSError) as exc:
            store.record(key,'routine stopped',dict(reason=str(exc)))
            self.disarm()
            self.tools.changed.emit()

    def start_listener(self):
        callback = self.trigger.emit
        token = secrets.token_urlsafe(32)
        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                authorized = self.path=='/review' and hmac.compare_digest(self.headers.get('Authorization','').encode(),'Bearer '.encode()+token.encode())
                if authorized:
                    callback(token)
                self.send_response(202 if authorized else 403)
                self.send_header('Content-Length','0')
                self.end_headers()
            def log_message(self,*_):
                pass
        class Listener(HTTPServer):
            def get_request(self):
                connection,address = super().get_request()
                connection.settimeout(2)
                return connection,address
        self.server = Listener(('127.0.0.1',0),Handler)
        self.secret = token
        Thread(target=self.server.serve_forever,kwargs={'poll_interval':0.15},daemon=True).start()

    def stop_listener(self,*_):
        if self.server:
            self.server.shutdown()
            self.server.server_close()
            self.server = None
        self.secret = ''

    def disarm(self,forget=True):
        if forget and self.routine:
            self.tools.studio.settings.remove('assistant/routines/'+self.routine['owner'][0].project)
        self.timer.stop()
        self.stop_listener()
        self.routine = None
