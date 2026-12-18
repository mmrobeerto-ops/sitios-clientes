import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from partials import head, nav, footer, MARK, WORD, B
import figuras
import cotizador

css = '''<style>
/* Portada */
.hero{padding:clamp(72px,11vw,168px) 0 clamp(48px,6vw,88px)}
.hero h1{max-width:13ch}
.hero-row{display:flex;justify-content:space-between;align-items:end;gap:32px;flex-wrap:wrap;margin-top:clamp(32px,4vw,56px)}
.hero-row p{font-size:clamp(17px,1.4vw,20px);color:var(--ink-2);max-width:42ch}

/* Reel a todo lo ancho */
.reel{position:relative;background:#FF5F14;aspect-ratio:16/8;overflow:hidden;display:grid;place-items:center}
.reel .browser{width:min(74%,1100px);height:84%;align-self:end;border-radius:14px 14px 0 0;display:flex;flex-direction:column}
.reel .browser .bar{flex:none}
.reel .view{position:relative;flex:1;overflow:hidden}
.reel .view img{width:100%;animation:reel 48s ease-in-out infinite alternate}
@keyframes reel{0%,5%{transform:translateY(0)}95%,100%{transform:translateY(calc(-100% + var(--vh,600px)))}}
.play{position:absolute;left:50%;top:50%;width:96px;height:96px;margin:-48px 0 0 -48px;border-radius:50%;border:0;background:rgba(20,20,20,.88);cursor:pointer;display:grid;place-items:center;transition:transform .5s var(--ease),background .4s var(--ease);z-index:3}
.play:hover{transform:scale(1.08);background:var(--ink)}
.play::before{content:"";width:0;height:0;border-left:22px solid #F4F1EA;border-top:13px solid transparent;border-bottom:13px solid transparent;margin-left:6px}
.play span{position:absolute;top:calc(100% + 12px);left:50%;transform:translateX(-50%);color:#F4F1EA;background:rgba(20,20,20,.88);padding:6px 14px;border-radius:999px;font-size:13px;letter-spacing:.08em;text-transform:uppercase;white-space:nowrap}
.modal{position:fixed;inset:0;z-index:100;background:#0B0B0A;display:grid;place-items:center;padding:72px 0}
.modal[hidden]{display:none}
.modal video{width:min(100%,calc((100vh - 144px) * 16 / 9));aspect-ratio:16/9;background:#000;display:block}
.close{position:absolute;top:18px;right:18px;width:48px;height:48px;border:0;background:none;cursor:pointer}
.close::before,.close::after{content:"";position:absolute;left:12px;right:12px;top:23px;height:2px;background:#fff;transform:rotate(45deg)}
.close::after{transform:rotate(-45deg)}
.reel-cap{display:flex;justify-content:space-between;gap:16px;padding-top:16px;font-size:15px;color:var(--ink-2)}
.reel-cap b{color:var(--ink);font-weight:500}
.live{display:inline-flex;align-items:center;gap:8px}
.live::before{content:"";width:7px;height:7px;border-radius:50%;background:#1DB954;box-shadow:0 0 0 3px rgba(29,185,84,.18)}

/* Intro gris */
.intro{}
.intro .wrap{display:grid;grid-template-columns:1.1fr 1fr;gap:clamp(32px,6vw,96px);align-items:start}
.intro h2{max-width:16ch}
.intro p{font-size:clamp(18px,1.5vw,21px);color:var(--ink);max-width:44ch;margin-bottom:36px}

/* Servicios + clientes */
.svc{display:grid;grid-template-columns:1.1fr 1fr;gap:clamp(32px,6vw,96px)}
.clients{display:grid;grid-template-columns:repeat(3,1fr);align-content:start;border-top:1px solid var(--line)}
.client{aspect-ratio:3/2;display:grid;place-items:center;text-align:center;padding:16px;border-bottom:1px solid var(--line);color:var(--ink-3);font-weight:600;letter-spacing:-.02em;font-size:clamp(16px,1.4vw,20px);line-height:1.1;transition:color .4s var(--ease)}
.client+.client{border-left:1px solid var(--line)}
.client:hover{color:var(--ink)}
.client small{display:block;font-weight:400;font-size:13px;letter-spacing:0;margin-top:6px}
.pillar{display:flex;justify-content:space-between;gap:16px;font-size:13px;letter-spacing:.12em;text-transform:uppercase;color:var(--accent);padding:32px 0 6px;border-bottom:1px solid var(--line)}
.pillar:first-child{padding-top:0}
.pillar span{color:var(--ink-3);letter-spacing:.08em}
.client.logo-c img{width:62%;max-height:58%;object-fit:contain;opacity:.55;transition:opacity .4s var(--ease)}
.client.logo-c:hover img{opacity:1}
.client.you{color:var(--ink-2);font-weight:500}
.client.you:hover{color:var(--copper-2)}
.clients-cap{grid-column:1/-1;padding-top:20px}

/* Casos a todo lo ancho */
.case{margin-bottom:clamp(72px,9vw,140px)}
.case .stage{aspect-ratio:16/8}
.case .stage img{transition:transform 1.4s var(--ease)}
.case:hover .stage .browser img{transform:scale(1.02)}
.case-info{display:grid;grid-template-columns:1.1fr 1fr;gap:24px;padding-top:24px;align-items:start}
.case-info h3{font-family:var(--serif);font-size:clamp(30px,3.2vw,48px);font-weight:500;letter-spacing:-.02em;line-height:1.05;color:var(--copper-2)}
.case-info p{font-size:clamp(17px,1.4vw,20px);margin-bottom:6px}
.case-info .tags{color:var(--ink-2);font-size:16px;margin-bottom:18px}
.case-meta{display:flex;flex-wrap:wrap;gap:6px 14px;font-size:13px;letter-spacing:.14em;text-transform:uppercase;color:var(--ink-2);margin-bottom:12px}
.case-meta b{color:var(--copper);font-weight:500}
.case-meta span+span::before{content:"·";margin-right:14px;color:var(--copper)}
@media (max-width:560px){.case-meta{font-size:11.5px;letter-spacing:.08em;gap:4px 10px}.case-meta span+span{flex-basis:100%}.case-meta span+span::before{display:none}}
.case-list{list-style:none;padding:0;margin:14px 0 16px;display:grid;gap:8px;color:var(--ink-2);font-size:16px}
.case-list li{position:relative;padding-left:22px}
.case-list li::before{content:"";position:absolute;left:0;top:.62em;width:10px;height:1px;background:var(--copper)}
.case-links{display:flex;flex-wrap:wrap;gap:14px 28px;align-items:center}
.live{display:inline-flex;align-items:center;gap:8px;height:40px;padding:0 16px;border:1px solid var(--copper);border-radius:4px;color:var(--copper-2);font-size:15px;transition:background .3s var(--ease),color .3s var(--ease)}
.live:hover{background:var(--copper);color:var(--accent-ink)}
.live::before{content:"";width:7px;height:7px;border-radius:50%;background:#3DDC84;box-shadow:0 0 0 3px rgba(61,220,132,.18)}
.bg-orange{background:#FF5F14}
.bg-green{background:#133A25}
.bg-tzx{background:radial-gradient(120% 90% at 50% 30%,#2A1A10 0%,#0E0C0B 70%)}
.tzx-brand{position:absolute;inset:0;display:grid;place-content:center;justify-items:center;gap:clamp(14px,2vw,26px)}
.tzx-esc{width:clamp(84px,11vw,150px);height:auto;animation:flota 6s ease-in-out infinite;filter:drop-shadow(0 18px 40px rgba(255,95,20,.25))}
.tzx-pal{width:clamp(180px,26vw,360px);height:auto}
.tzx-sw{display:flex;gap:8px}.tzx-sw i{width:22px;height:22px;border-radius:50%;border:1px solid rgba(244,237,228,.25)}
.duo{display:flex;gap:clamp(16px,3vw,48px);align-items:center;justify-content:center;width:100%;height:100%;padding:6% 0}
.duo .phone.solo{width:min(26%,280px)}
.duo .phone.solo:last-child{transform:translateY(8%)}
.pending{color:#fff;text-align:center}
.pending b{display:block;font-size:clamp(32px,5vw,72px);font-weight:600;letter-spacing:-.05em;line-height:1}
.pending small{display:block;margin-top:14px;font-size:14px;opacity:.7}

/* Ding */
.ding .wrap{display:grid;grid-template-columns:1fr 1fr;gap:clamp(32px,6vw,96px);align-items:start}
.ding h2{margin-top:16px;max-width:15ch}
.ding .lead{color:var(--ink-2);margin-top:24px;max-width:46ch;font-size:clamp(17px,1.4vw,19px)}
.ding-usos{list-style:none;padding:0;margin:24px 0 0;display:grid;gap:10px;max-width:52ch}
.ding-usos li{display:grid;grid-template-columns:92px 1fr;gap:12px;font-size:15px;border-bottom:1px solid var(--line);padding-bottom:10px}
.ding-usos b{color:var(--copper);font-weight:600}
.ding-usos span{color:var(--ink-2)}
.ding-no{margin-top:14px;color:var(--ink-2);font-size:14px;max-width:52ch}
.ding-ej{margin-top:32px;border:1px solid var(--line);border-radius:18px;padding:clamp(20px,2.4vw,28px)}
.ding-ej h3{font-size:18px;font-weight:600;letter-spacing:-.02em}
.ding-ej ul{list-style:none;padding:0;margin:14px 0 0;display:grid;gap:6px;font-size:15px}
.ding-ej li{display:flex;justify-content:space-between;gap:12px;border-bottom:1px dashed var(--line);padding-bottom:6px}
.ding-ej li span{color:var(--ink-2);white-space:nowrap}
.ding-res{display:flex;flex-wrap:wrap;align-items:baseline;gap:6px 14px;margin-top:16px}
.ding-res b{font-size:clamp(30px,3vw,40px);font-weight:500;letter-spacing:-.045em;line-height:1}
.ding-res small{color:var(--ink-2);font-size:14px}
.ding-ok{display:inline-block;font-size:12px;letter-spacing:.1em;text-transform:uppercase;color:var(--copper);border:1px solid currentColor;border-radius:99px;padding:3px 10px}
.ding-vs{margin-top:10px;color:var(--ink-2);font-size:14px}
.ding-chart h3{font-size:18px;font-weight:600;letter-spacing:-.02em;margin-top:12px}
.ding-chart>p{color:var(--ink-2);font-size:14px;margin-top:6px;max-width:48ch}
.ding-bars{list-style:none;padding:0;margin:24px 0 0;display:grid;gap:16px}
.ding-bars li{display:grid;grid-template-columns:92px 1fr 34px;align-items:center;gap:12px;font-size:15px}
.ding-bars .bar{height:14px;border-radius:99px;background:var(--line);overflow:hidden}
.ding-bars .bar i{display:block;height:100%;border-radius:inherit;background:var(--ink-3)}
.ding-bars li.me{font-weight:600}
.ding-bars li.me .bar i{background:var(--accent)}
.ding-bars b{text-align:right;font-weight:600}
.ding-nota{margin-top:24px;color:var(--ink-2);font-size:14px;max-width:52ch;border-top:1px solid var(--line);padding-top:16px}
@media (max-width:900px){.ding .wrap{grid-template-columns:1fr}}

/* Banda TZANIX */
.band{background:var(--surface);color:var(--ink)}
.band .wrap{display:grid;grid-template-columns:1.1fr 1fr;gap:clamp(32px,6vw,96px)}
.band .label{color:var(--copper)}
.arch-wrap{grid-column:1/-1;margin-top:clamp(40px,5vw,72px);border-top:1px solid var(--line);padding-top:28px}
.arch{display:block;width:100%;height:auto;margin-top:24px}
.arch .n{fill:#1E1B19;stroke:#3A3531;stroke-width:1.5}
.arch .n.acc{stroke:var(--accent)}
.arch .t{fill:var(--ink);font:600 19px var(--sans);text-anchor:middle;letter-spacing:-.02em}
.arch .s{fill:var(--ink-2);font:400 13px var(--sans);text-anchor:middle}
.arch .tiny{font-size:12px}.arch .bad-t{fill:var(--accent)}
.arch .ln{stroke:#4A433E;stroke-width:2;fill:none}.arch .dash{stroke-dasharray:4 5}
.arch .ok{fill:var(--ink)}.arch .bad{fill:var(--accent)}
.arch-v{display:none;max-width:340px;margin-inline:auto}
.arch circle{pointer-events:none}
.live-metrics{grid-column:1/-1;margin-top:40px}
.lm-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:24px;margin-top:16px}
.lm-grid b{display:block;font-size:clamp(34px,4vw,56px);font-weight:500;letter-spacing:-.045em;line-height:1}
.lm-grid span{color:var(--ink-2);font-size:14px}
.tz-logo{width:clamp(180px,18vw,260px);height:auto}
.band h2{margin-top:16px;max-width:14ch}
.band p{color:var(--ink-2);margin-top:24px;max-width:44ch;font-size:clamp(17px,1.4vw,19px)}
.band .more{color:var(--ink);margin-top:32px}
.specs{list-style:none;align-self:end}
.specs li{display:flex;justify-content:space-between;gap:24px;padding:18px 0;border-top:1px solid var(--line);font-size:17px}
.specs li span{color:var(--ink-2);text-align:right}
.tzx{grid-column:1/-1;margin-top:clamp(40px,5vw,72px);border-top:1px solid var(--line);padding-top:28px}
.tzx-grid{list-style:none;display:grid;grid-template-columns:repeat(3,1fr);gap:1px;background:var(--line);border:1px solid var(--line);border-radius:18px;overflow:hidden;margin-top:24px}
.tzx-grid li{background:var(--surface);padding:clamp(22px,2.4vw,34px);display:flex;flex-direction:column;gap:10px;transition:background .4s var(--ease)}
.tzx-grid li:hover{background:#1E1B19}
.tzx-grid i{font-style:normal;color:var(--copper);font:500 13px var(--mono,monospace);letter-spacing:.08em}
.tzx-grid b{font-size:clamp(19px,1.6vw,23px);font-weight:500;letter-spacing:-.02em}
.tzx-grid span{color:var(--ink-2);font-size:15px;line-height:1.5}
.arch-wrap figcaption{display:block}

/* Proceso */
.steps{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));column-gap:28px}
.step{padding:24px 0 0;border-top:1px solid var(--copper)}

.step .n{font-size:14px;color:var(--ink-2);font-variant-numeric:tabular-nums}
.step h3{font-size:22px;font-weight:500;letter-spacing:-.025em;margin:28px 0 10px}
.step-foto{margin:0 0 24px;border-radius:16px;overflow:hidden;aspect-ratio:4/3;background:var(--surface)}
.step-foto img{width:100%;height:100%;object-fit:cover;display:block;filter:saturate(.92) sepia(.08);transition:transform 1.4s var(--ease),filter .6s var(--ease)}
.step:hover .step-foto img{transform:scale(1.04);filter:none}
.step p{color:var(--ink-2);font-size:16px}

/* Showreel */
.reel2{padding:clamp(8px,2vw,24px) 0 0}
.reel2-box{position:relative;aspect-ratio:16/9;overflow:hidden;border-radius:4px;background:#121010;box-shadow:0 0 0 1px var(--line),0 40px 90px -50px rgba(0,0,0,.9)}
.reel2-box video{width:100%;height:100%;object-fit:cover;display:block}
.reel2-full{position:absolute;right:18px;bottom:18px;display:inline-flex;align-items:center;gap:10px;height:44px;padding:0 18px;border:0;border-radius:4px;background:rgba(26,24,23,.72);color:var(--copper-2);box-shadow:inset 0 0 0 1px var(--copper);font:inherit;font-size:14px;font-weight:500;cursor:pointer;backdrop-filter:blur(8px);-webkit-backdrop-filter:blur(8px);transition:background .3s,color .3s}
.reel2-full::before{content:"";width:11px;height:11px;border:1.6px solid currentColor;border-radius:2px}
.reel2-snd{position:absolute;left:18px;bottom:18px;display:inline-flex;align-items:center;gap:10px;height:44px;padding:0 18px 0 14px;border:0;border-radius:4px;background:var(--gold);color:var(--accent-ink);font:inherit;font-size:14px;font-weight:600;cursor:pointer;box-shadow:0 10px 28px -12px rgba(0,0,0,.6)}
.reel2-snd i{width:18px;height:14px;background:currentColor;-webkit-mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 18 14'%3E%3Cpath d='M0 4h4l5-4v14l-5-4H0z'/%3E%3Cpath d='M12 4l5 6M17 4l-5 6' stroke='%23000' stroke-width='1.8'/%3E%3C/svg%3E") center/contain no-repeat;mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 18 14'%3E%3Cpath d='M0 4h4l5-4v14l-5-4H0z'/%3E%3Cpath d='M12 4l5 6M17 4l-5 6' stroke='%23000' stroke-width='1.8'/%3E%3C/svg%3E") center/contain no-repeat}
.reel2-snd.on{background:rgba(26,24,23,.72);color:var(--copper-2);box-shadow:inset 0 0 0 1px var(--copper);backdrop-filter:blur(8px);-webkit-backdrop-filter:blur(8px)}
.reel2-snd.on i{-webkit-mask-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 18 14'%3E%3Cpath d='M0 4h4l5-4v14l-5-4H0z'/%3E%3Cpath d='M12 3.5c2 1.8 2 5.2 0 7M14.5 1.5c3.2 3 3.2 8 0 11' fill='none' stroke='%23000' stroke-width='1.6'/%3E%3C/svg%3E");mask-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 18 14'%3E%3Cpath d='M0 4h4l5-4v14l-5-4H0z'/%3E%3Cpath d='M12 3.5c2 1.8 2 5.2 0 7M14.5 1.5c3.2 3 3.2 8 0 11' fill='none' stroke='%23000' stroke-width='1.6'/%3E%3C/svg%3E")}
.reel2-full:hover{background:rgba(214,164,135,.18);color:var(--ink)}
@media (max-width:560px){.reel2 .wrap{padding:0}.reel2-box{border-radius:0}.reel2-full{right:10px;bottom:10px;height:38px;width:38px;padding:0;justify-content:center}.reel2-full span{display:none}.reel2-snd{left:10px;bottom:10px;height:38px;padding:0 12px 0 10px;font-size:13px}}

/* Nosotros */
.firma{margin:0 auto clamp(48px,7vw,104px);width:min(100%,620px);filter:drop-shadow(0 30px 40px rgba(0,0,0,.45))}
.firma img{width:100%;height:auto;display:block}
.about{display:grid;grid-template-columns:1.1fr 1fr;gap:clamp(32px,6vw,96px)}
.about .story{font-size:clamp(24px,2.6vw,38px);letter-spacing:-.035em;line-height:1.2}
.about .story b{font-weight:600;color:var(--copper-2)}
.about .sub{color:var(--ink-2);margin-top:24px;max-width:48ch}
.tools{border-top:1px solid var(--line);align-self:start}
.tools a{display:flex;justify-content:space-between;align-items:baseline;gap:16px;padding:22px 0;border-bottom:1px solid var(--line);transition:padding .5s var(--ease)}
.tools a:hover{padding-left:10px}
.tools b{font-weight:600;font-size:17px;letter-spacing:.14em;text-transform:uppercase}
.tools span{color:var(--ink-2);font-size:15px;text-align:right}
.principles{display:grid;grid-template-columns:repeat(3,1fr);gap:clamp(16px,2vw,28px);margin-top:clamp(56px,7vw,96px)}
.principle{background:var(--surface);border-radius:4px;padding:clamp(24px,3vw,40px);min-height:240px;display:flex;flex-direction:column;justify-content:space-between}
.principle svg{width:28px;height:28px;color:var(--copper)}
.principle{box-shadow:inset 0 0 0 1px var(--line)}
.principle h3{font-size:clamp(22px,2vw,28px);font-weight:500;letter-spacing:-.03em;margin-top:48px}
.principle p{color:var(--ink-2);font-size:16px;margin-top:6px}

.stone{background:#EFEBE0;border-radius:4px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:28px;padding:clamp(40px,6vw,88px) 24px;align-self:stretch}

.stone figcaption{text-align:center}
.symbol{display:grid;grid-template-columns:1fr 1.1fr;gap:clamp(32px,6vw,96px);align-items:center}
.symbol .stone{min-height:clamp(380px,42vw,620px)}
.meaning{list-style:none;margin-top:clamp(32px,4vw,56px);border-top:1px solid var(--line)}
.meaning li{display:grid;grid-template-columns:56px 1fr;gap:16px;padding:26px 0;border-bottom:1px solid var(--line)}
.meaning .n{font-size:14px;color:var(--copper-2);padding-top:6px;font-variant-numeric:tabular-nums}
.meaning h3{font-size:clamp(21px,1.9vw,26px);font-weight:500;letter-spacing:-.03em;margin-bottom:6px}
.meaning p{color:var(--ink-2);max-width:48ch}

.demo{display:grid;grid-template-columns:1fr 1fr;gap:clamp(32px,6vw,96px);align-items:center}
.demo-p{color:var(--ink-2);margin-top:20px;max-width:44ch;font-size:clamp(17px,1.4vw,19px)}
.chips{display:flex;gap:10px;flex-wrap:wrap;margin-top:28px}
.chip{border:0;cursor:pointer;font:inherit;font-size:15px;padding:10px 18px;border-radius:999px;background:var(--surface);color:var(--ink);box-shadow:inset 0 0 0 1px var(--line);transition:background .3s,box-shadow .3s}
.chip[aria-selected="true"]{background:var(--gold);color:var(--accent-ink);box-shadow:none}
.demo-note{color:var(--ink-3);font-size:13px;margin-top:20px;max-width:46ch}
.phone-chat{background:#0B141A;border-radius:28px;overflow:hidden;box-shadow:0 0 0 1px var(--line),0 30px 70px -40px rgba(0,0,0,.8);display:flex;flex-direction:column;height:min(620px,80vh);max-width:440px;width:100%;justify-self:center}
.pc-head{display:flex;align-items:center;gap:12px;padding:16px 18px;background:#1F2C33}
.pc-head i{width:40px;height:40px;border-radius:50%;background:var(--accent);color:var(--accent-ink);display:grid;place-items:center;font-style:normal;font-weight:700}
.pc-head b{font-weight:600;font-size:16px}.pc-head small{display:flex;align-items:center;gap:6px;color:#8696A0;font-size:13px}
.pc-head .dot{width:7px;height:7px;border-radius:50%;background:#25D366}
.pc-body{flex:1;overflow-y:auto;padding:18px 14px;display:flex;flex-direction:column;gap:8px;background:#0B141A}
.bub{max-width:82%;padding:9px 12px;border-radius:12px;font-size:15px;line-height:1.4;animation:pop .35s var(--ease)}
.bub.in{background:#202C33;color:#E9EDEF;align-self:flex-start;border-top-left-radius:4px}
.bub.out{background:#005C4B;color:#E9EDEF;align-self:flex-end;border-top-right-radius:4px}
.typing{display:inline-flex;gap:4px;align-items:center}.typing i{width:6px;height:6px;border-radius:50%;background:#8696A0;animation:tp 1s infinite}
.typing i:nth-child(2){animation-delay:.15s}.typing i:nth-child(3){animation-delay:.3s}
@keyframes tp{50%{opacity:.3;transform:translateY(-2px)}}@keyframes pop{from{opacity:0;transform:translateY(6px)}}
.pc-sugs{display:flex;flex-direction:column;gap:8px;padding:12px 14px 16px;background:#0B141A;border-top:1px solid #1F2C33}
.sug{border:0;cursor:pointer;text-align:left;font:inherit;font-size:14px;padding:10px 14px;border-radius:12px;background:transparent;color:#53BDEB;box-shadow:inset 0 0 0 1px #2A3942;transition:background .25s}
.sug:hover{background:#111B21}.sug:disabled{opacity:.4;cursor:default}
.pc-input[hidden]{display:none}
.pc-input{display:flex;gap:8px;padding:10px 12px;background:#1F2C33}
.pc-input input{flex:1;min-width:0;border:0;border-radius:999px;padding:0 16px;height:44px;background:#2A3942;color:#E9EDEF;font:inherit;outline:none}
.pc-input .pill{height:44px;width:44px;padding:0}

/* Precios */
.price-group{display:flex;justify-content:space-between;align-items:baseline;gap:16px;font-size:13px;letter-spacing:.12em;text-transform:uppercase;color:var(--accent);padding-bottom:10px;border-bottom:1px solid var(--line);margin:0 0 0}
.price-group span{color:var(--ink-3);letter-spacing:.08em}
.price-group+.prices{margin-bottom:clamp(48px,6vw,80px)}
.prices{display:grid;grid-template-columns:repeat(3,1fr);gap:0}
.price{padding:28px 28px 32px 0;display:flex;flex-direction:column;gap:12px}
.price+.price{padding-left:28px;border-left:1px solid var(--line)}
.price h3{font-size:22px;font-weight:500;letter-spacing:-.025em;display:flex;align-items:center;gap:10px;flex-wrap:wrap}
.price .tag{font-size:12px;font-weight:600;letter-spacing:.04em;text-transform:uppercase;color:var(--accent-ink);background:var(--accent);padding:3px 10px;border-radius:999px}
.price .amt{font-family:var(--serif);color:var(--copper-2);font-size:clamp(28px,2.6vw,38px);font-weight:500;letter-spacing:-.01em;line-height:1.1;font-variant-numeric:tabular-nums}
.price .amt small{font-size:16px;color:var(--ink-2);font-weight:400;letter-spacing:0}
.price .was{font-size:14px;color:var(--ink-3)}
.price .was s{text-decoration-thickness:1px}
.price p{color:var(--ink-2);font-size:16px}
.price ul{list-style:none;padding:0;margin:4px 0 0;display:flex;flex-direction:column;gap:6px;font-size:15px;color:var(--ink-2)}
.price li::before{content:"— ";color:var(--copper)}
.launch{display:inline-flex;align-items:center;gap:10px;font-size:15px;color:var(--ink);background:var(--surface);padding:10px 16px;border-radius:999px;margin-bottom:clamp(36px,4vw,56px)}
.launch b{color:var(--accent);font-weight:600}
.terms{display:grid;grid-template-columns:repeat(3,1fr);gap:20px 28px;border-top:1px solid var(--line);padding-top:28px;font-size:15px;color:var(--ink-2)}
.terms b{display:block;color:var(--ink);font-weight:500;margin-bottom:4px}
.price-cta{display:flex;gap:16px;flex-wrap:wrap;margin-top:clamp(36px,4vw,56px)}
.pill.ghost{background:transparent;color:var(--copper-2);box-shadow:inset 0 0 0 1px var(--copper)}
.pill.ghost:hover{background:rgba(214,164,135,.1);color:var(--ink)}
@media (max-width:960px){
  .prices,.terms{grid-template-columns:1fr}
  .price,.price+.price{padding:28px 0;border-left:0}
  .price+.price{border-top:1px solid var(--line)}
}

/* ===== Portada clara ===== */
.hero2{position:relative;overflow:hidden;isolation:isolate;margin-top:-77px;min-height:min(100vh,980px);display:flex;align-items:center;padding:calc(77px + clamp(56px,7vw,120px)) 0 clamp(72px,8vw,128px);border-bottom:1px solid var(--line)}
.hero2>.wrap{width:100%}
@media (min-width:901px){.hero2>.wrap>h1{max-width:10.5ch;font-size:clamp(48px,5.4vw,96px)}}
.hero-bg{position:absolute;inset:0;z-index:-1;background:#1A1817}
.hero-bg img{width:100%;height:100%;object-fit:cover;object-position:60% 50%}
.hero-bg::after{content:"";position:absolute;inset:0;background:linear-gradient(90deg,rgba(20,18,17,.94) 0%,rgba(20,18,17,.86) 30%,rgba(20,18,17,.45) 55%,rgba(20,18,17,.08) 80%,rgba(20,18,17,0) 100%),linear-gradient(0deg,rgba(20,18,17,.7) 0%,rgba(20,18,17,0) 25%),linear-gradient(180deg,rgba(20,18,17,.55) 0%,rgba(20,18,17,0) 18%)}
@media (max-width:900px){
  .hero2{min-height:min(100svh,920px);align-items:flex-end;padding:calc(77px + 48px) 0 clamp(40px,10vw,72px)}
  .hero-bg img{object-position:58% 50%}
  .hero-bg::after{background:linear-gradient(180deg,rgba(20,18,17,.5) 0%,rgba(20,18,17,.25) 22%,rgba(20,18,17,.72) 48%,rgba(20,18,17,.93) 70%,#141211 100%)}
}
.hero2 .wrap{position:relative;z-index:1}
.hero-sub{font-size:clamp(17px,1.4vw,20px);color:var(--ink-2);max-width:46ch;margin-top:clamp(24px,3vw,36px)}
.hero-cta{display:flex;gap:14px;flex-wrap:wrap;margin-top:clamp(28px,3vw,40px)}
.hero2 h1{max-width:15ch;font-size:clamp(44px,6.6vw,108px)}
.intro2{padding:clamp(64px,9vw,140px) 0 0}
.intro2 p{font-size:clamp(22px,2.4vw,36px);line-height:1.3;letter-spacing:-.025em;max-width:30ch}
.svc2 .label{display:block;margin-bottom:12px}
.acc.big summary{font-family:var(--serif);font-weight:400;font-size:clamp(28px,3.4vw,52px);letter-spacing:-.02em;padding:clamp(16px,1.6vw,24px) 0}
.acc.big .body{max-width:none;display:grid;grid-template-columns:minmax(0,56ch) 1fr;column-gap:clamp(24px,5vw,96px);align-items:start;font-size:clamp(16px,1.2vw,19px)}
.acc.big .body ul{grid-column:1}
.acc.big .obj3d{grid-column:2;grid-row:1/span 3;width:min(100%,380px);height:auto;justify-self:center;animation:flota 6s ease-in-out infinite}
@keyframes flota{50%{transform:translateY(-12px)}}
.logos{padding:clamp(24px,4vw,64px) 0 clamp(64px,8vw,120px)}
.logo-grid{display:grid;grid-template-columns:repeat(4,1fr);border-top:1px solid var(--line);margin-bottom:28px}
.logo-grid a{aspect-ratio:3/2;display:grid;place-items:center;text-align:center;border-bottom:1px solid var(--line);color:var(--ink-2);font-weight:500;font-size:clamp(17px,1.4vw,21px)}
.logo-grid a+a{border-left:1px solid var(--line)}
.logo-grid img{width:56%;max-height:56%;object-fit:contain;filter:sepia(.35) saturate(.8);opacity:.55;transition:opacity .4s var(--ease),filter .4s var(--ease)}
.logo-grid a:hover img{opacity:1;filter:none}
.logo-grid small{display:block;font-size:14px;font-weight:400;margin-top:6px}
.inds{padding-bottom:clamp(64px,8vw,120px)}
.ind-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:clamp(12px,1.4vw,20px)}
.ind{position:relative;overflow:hidden;min-height:clamp(340px,32vw,480px);background:linear-gradient(160deg,#262321,#1A1817 70%);color:var(--ink);box-shadow:inset 0 0 0 1px var(--line);padding:clamp(24px,2.4vw,36px);display:flex;flex-direction:column;border-radius:4px}
.ind .label{color:var(--copper)}
.ind h2{font-size:clamp(30px,2.8vw,44px);margin-top:14px;max-width:13ch;position:relative;z-index:1}
.ind-go{margin-top:auto;font-size:15px;color:var(--ink-2);position:relative;z-index:1;transition:color .3s}
.ind:hover .ind-go{color:var(--copper-2)}
.ind .orb{position:absolute;right:-60px;bottom:-60px;width:260px;height:260px;border-radius:50%;background:radial-gradient(circle at 32% 28%,#4C4440 0,#2A2523 40%,#151312 80%)}
.ind .orb::after{content:"";position:absolute;left:30px;top:20px;width:34px;height:34px;border-radius:50%;background:radial-gradient(circle at 35% 30%,#FBE6D6 0,#D2A083 55%,#8E5B43 100%);box-shadow:0 0 40px 8px rgba(214,164,135,.35);transition:transform .8s var(--ease)}
.ind:hover .orb::after{transform:translate(-20px,-14px)}
@media (max-width:960px){
  .acc.big .body{grid-template-columns:1fr}
  .acc.big .obj3d{grid-column:1;grid-row:auto;width:min(72%,300px);margin-top:20px}
  .ind-grid{grid-template-columns:1fr}
  .ind{min-height:300px}
  .ind .orb{width:150px;height:150px;right:-36px;bottom:-36px}
  .ind .orb::after{left:14px;top:10px;width:26px;height:26px}
}
@media (max-width:560px){
  .logo-grid{grid-template-columns:1fr 1fr}
  .logo-grid a:nth-child(odd){border-left:0}
  .logo-grid .you{padding:20px}
}

.hero-tag{font-size:13px;font-weight:500;letter-spacing:.14em;text-transform:uppercase;color:var(--copper-2);display:inline-flex;align-items:center;gap:10px;margin-bottom:24px;padding:9px 16px;border:1px solid rgba(214,164,135,.45);border-radius:999px;background:rgba(20,18,17,.72);backdrop-filter:blur(10px);-webkit-backdrop-filter:blur(10px)}
.hero-tag::before{content:"";width:6px;height:6px;border-radius:50%;background:var(--copper-2)}
@media (max-width:560px){.hero-tag{font-size:12px;letter-spacing:.1em}}
/* Preguntas */
.faq{display:grid;grid-template-columns:1.1fr 1fr;gap:clamp(32px,6vw,96px)}
.faq .acc{border-top:1px solid var(--line)}

/* Contacto */
.contact-grid{display:grid;grid-template-columns:1.1fr 1fr;gap:clamp(32px,6vw,96px);margin-top:clamp(36px,4vw,56px)}
.wa-btn{margin-top:28px;align-self:start}
.field{border-bottom:1px solid var(--line);transition:border-color .3s var(--ease)}
.field:focus-within{border-color:var(--ink)}
.field label{display:block;font-size:14px;color:var(--ink-2);padding-top:18px}
.field input,.field select,.field textarea{width:100%;border:0;outline:none;background:none;font:inherit;font-size:20px;padding:6px 0 14px;color:var(--ink);border-radius:0;-webkit-appearance:none;appearance:none}
.form-foot{display:flex;justify-content:space-between;align-items:center;gap:16px;margin-top:28px;flex-wrap:wrap}
.form-foot small{color:var(--ink-2);font-size:14px;max-width:38ch}
.form-foot small a{text-decoration:underline;text-underline-offset:3px;color:var(--ink)}
.field textarea{resize:vertical;font-size:18px;min-height:3.2em}
.interes{padding:18px 0 20px;border-bottom:1px solid var(--line)}
.interes>p{font-size:14px;color:var(--ink-2);margin-bottom:12px}
.opts{display:flex;flex-wrap:wrap;gap:8px}
.opts label{cursor:pointer}
.opts input{position:absolute;opacity:0;pointer-events:none}
.opts span{display:inline-block;padding:9px 14px;border-radius:999px;font-size:15px;box-shadow:inset 0 0 0 1px var(--line);color:var(--ink-2);transition:background .3s var(--ease),color .3s var(--ease),box-shadow .3s var(--ease)}
.opts label:hover span{color:var(--ink);box-shadow:inset 0 0 0 1px var(--ink-2)}
.opts input:checked+span{background:var(--gold);color:var(--accent-ink);box-shadow:none}
.opts input:focus-visible+span{outline:2px solid var(--copper);outline-offset:2px}

/* Resultados con foto */
.res-grid{display:grid;grid-template-columns:minmax(0,.9fr) minmax(0,1.1fr);gap:clamp(36px,6vw,104px);align-items:center}
.res-foto{position:relative;margin:0;border-radius:22px;overflow:hidden;aspect-ratio:4/5;box-shadow:0 40px 90px -50px rgba(214,164,135,.45)}
.res-img,.diag-img{width:100%;height:100%;object-fit:cover;display:block;transition:transform 1.6s var(--ease)}
.res-foto:hover .res-img,.diag-foto:hover .diag-img{transform:scale(1.035)}
.res-foto figcaption{position:absolute;left:18px;bottom:18px;padding:14px 18px;border-radius:14px;background:rgba(20,17,15,.72);-webkit-backdrop-filter:blur(10px);backdrop-filter:blur(10px);box-shadow:inset 0 0 0 1px rgba(244,237,228,.14)}
.res-foto figcaption b{display:block;font-size:24px;font-weight:500;color:var(--copper);letter-spacing:-.02em}
.res-foto figcaption span{font-size:13px;color:var(--ink-2)}
.res2 h2{margin-top:16px;max-width:13ch}
.res-list{list-style:none;margin-top:clamp(28px,3vw,44px);border-top:1px solid var(--line)}
.res-list li{display:grid;grid-template-columns:48px 1fr;gap:12px;padding:22px 0;border-bottom:1px solid var(--line)}
.res-list i{font-style:normal;color:var(--copper);font-size:14px;padding-top:6px}
.res-list h3{font-size:clamp(20px,1.8vw,26px);font-weight:500;letter-spacing:-.02em}
.res-list p{color:var(--ink-2);margin-top:6px;max-width:48ch}

/* Elige cómo empezar */
.paths{display:grid;grid-template-columns:repeat(3,1fr);gap:clamp(12px,1.4vw,20px)}
.path{display:flex;flex-direction:column;gap:14px;padding:clamp(26px,2.6vw,40px);border-radius:20px;background:var(--surface);box-shadow:inset 0 0 0 1px var(--line);transition:transform .5s var(--ease),box-shadow .5s var(--ease)}
.path:hover{transform:translateY(-4px);box-shadow:inset 0 0 0 1px var(--copper)}
.path.hot{background:linear-gradient(160deg,#2A1A10 0%,var(--surface) 70%);box-shadow:inset 0 0 0 1px rgba(214,164,135,.45)}
.path .chip{align-self:flex-start;font-size:12px;font-weight:600;letter-spacing:.08em;text-transform:uppercase;padding:7px 12px;border-radius:999px;background:rgba(214,164,135,.14);color:var(--copper)}
.path h3{font-size:clamp(26px,2.4vw,36px);font-weight:500;letter-spacing:-.03em;line-height:1.05}
.path p{color:var(--ink-2);flex:1}
.path b{font-weight:500;font-size:15px}
.path .pill{align-self:flex-start;margin-top:6px}

/* Banda de diagnóstico */
.diag{padding:clamp(24px,4vw,64px) 0 clamp(72px,9vw,140px)}
.diag-grid{display:grid;grid-template-columns:minmax(0,1.15fr) minmax(0,.85fr);gap:clamp(32px,6vw,96px);align-items:center;padding:clamp(28px,4vw,64px);border-radius:28px;background:radial-gradient(120% 120% at 0% 0%,#2A1A10 0%,var(--surface) 60%);box-shadow:inset 0 0 0 1px var(--line)}
.diag h2{margin-top:16px;font-size:clamp(40px,5.4vw,88px);line-height:1;letter-spacing:-.03em;max-width:12ch}
.diag p{color:var(--ink-2);margin:24px 0 32px;max-width:46ch;font-size:clamp(17px,1.4vw,19px)}
.diag-foto{margin:0;border-radius:20px;overflow:hidden;aspect-ratio:4/5}
@media (max-width:900px){
  .res-grid,.diag-grid,.paths{grid-template-columns:1fr}
  .res-foto{aspect-ratio:4/4}
  .diag-foto{aspect-ratio:4/3;order:-1}
}

@media (max-width:960px){
  .reel{aspect-ratio:4/5}
  .reel .browser{width:min(72%,340px);height:90%;border-radius:30px 30px 0 0;box-shadow:0 0 0 7px #0A0A0A,0 40px 80px -20px rgba(0,0,0,.5)}
  .reel .browser .bar{display:none}
  .play{width:76px;height:76px;margin:-38px 0 0 -38px}
  .intro .wrap,.svc,.band .wrap,.about,.faq,.contact-grid,.case-info,.symbol,.demo{grid-template-columns:1fr}
  .symbol .stone{min-height:0}
  .meaning li{grid-template-columns:40px 1fr}
  .case .stage{aspect-ratio:4/5}
  .case .stage .browser{transform:translateY(-14%)}
  .duo .phone.solo{width:42%}
  .arch-h{display:none}.arch-v{display:block}
  .lm-grid{grid-template-columns:1fr;gap:16px}
  .tzx-grid{grid-template-columns:1fr}
  .steps{grid-template-columns:repeat(2,minmax(0,1fr));row-gap:44px}
  .step:nth-child(3){padding-left:0}
  .principles{grid-template-columns:1fr}.principle{min-height:0}
  .case-wrap{padding:0}
  .case-info{padding-left:var(--gutter);padding-right:var(--gutter)}
}
@media (max-width:560px){
  .reel-cap{flex-direction:column;gap:2px;padding-left:var(--gutter);padding-right:var(--gutter)}
  .reel-wrap{padding:0}
  .steps{grid-template-columns:1fr}
  .step,.step+.step{padding-left:0;padding-right:0}
  .step h3{margin-top:20px}
  .specs li,.tools a{flex-direction:column;gap:2px}.specs li span,.tools span{text-align:left}
  .clients{grid-template-columns:1fr 1fr}
  .client.logo-c img{width:62%;max-height:58%;object-fit:contain;opacity:.55;transition:opacity .4s var(--ease)}
.client.logo-c:hover img{opacity:1}
.client.you{grid-column:1/-1;aspect-ratio:auto;padding:28px;border-left:0}
}
</style>
'''

body = f'''
<main id="top">

<section class="hero2">
  <div class="hero-bg" aria-hidden="true"><img src="img/gente/hero-marca-1400.webp" srcset="img/gente/hero-marca-800.webp 800w, img/gente/hero-marca-1400.webp 1400w, img/gente/hero-marca-2400.webp 2400w" sizes="100vw" alt="" width="2400" height="1340" fetchpriority="high" decoding="async"></div>
  <div class="wrap">
    <p class="hero-tag rv">Diseño · IA · Servidores</p>
    <h1 class="rv">Tetl Digital: páginas web e IA que le traen clientes a tu negocio.</h1>
    <div class="hero-cta rv"><a class="pill" href="#empezar">Pedir diagnóstico gratis</a><a class="pill light" href="#trabajo">Ver nuestro trabajo</a></div>
  </div>
</section>

<section class="intro2">
  <div class="wrap">
    <p class="rv">Creamos páginas web, agentes de IA y servidores para negocios que quieren más clientes y menos trabajo. Diseño, tecnología e inteligencia artificial en un solo equipo.</p>
  </div>
</section>

<section class="sec svc2" id="servicios">
  <div class="wrap">
    <div class="sec-head rv"><h2>Lo que hacemos</h2><span class="label">Toca una tarjeta para ver más</span></div>
    @@SERVICIOS@@
  </div>
</section>

<section class="sec res2" id="resultados">
  <div class="wrap res-grid">
    <figure class="res-foto rv"><img class="res-img" src="img/gente/datos-equipo-640.webp" srcset="img/gente/datos-equipo-640.webp 640w, img/gente/datos-equipo-1200.webp 1200w" sizes="(max-width:900px) 92vw, 44vw" alt="Persona revisando en una pantalla transparente los clientes y resultados de su negocio" width="1200" height="1500" loading="lazy">
      <figcaption><b>+ clientes</b><span>medidos cada mes en tu reporte</span></figcaption>
    </figure>
    <div>
      <span class="label rv">Lo que cambia en tu negocio</span>
      <h2 class="rv">Más clientes. Menos trabajo. Todo medido.</h2>
      <ol class="res-list">
        <li class="rv"><i>01</i><div><h3>Clientes que llegan solos</h3><p>Tu página, tus anuncios y tu ficha de Google trabajan juntos para que te encuentren cuando te buscan, también en ChatGPT y Gemini.</p></div></li>
        <li class="rv"><i>02</i><div><h3>Nadie se queda sin respuesta</h3><p>Un agente de IA contesta por WhatsApp a cualquier hora y cada mensaje queda en tu tablero de seguimiento.</p></div></li>
        <li class="rv"><i>03</i><div><h3>Decisiones con datos reales</h3><p>Cada mes sabes cuántas visitas, mensajes y clientes trajo cada peso invertido. Sin adivinar.</p></div></li>
      </ol>
    </div>
  </div>
</section>

<section class="logos" aria-label="Clientes">
  <div class="wrap">
    <div class="logo-grid rv">
      <a href="casos/aliado-zona-este.html"><img src="img/clientes/aliado-crema.png" alt="Aliado Zona Este" width="675" height="545" loading="lazy"></a>
      <a href="casos/bigs-lawn-service.html"><img src="img/clientes/bigs-crema.png" alt="Big's Lawn Service" width="682" height="494" loading="lazy"></a>
      <a href="#tzanix"><img src="img/clientes/tzanix-crema.png" alt="TZANIX" width="1044" height="493" loading="lazy"></a>
      <a href="#contacto" class="you"><span>Tu negocio<small>Hablemos →</small></span></a>
    </div>
    <a href="#trabajo" class="more dim rv"><span>Ver todos los proyectos</span><i>→</i></a>
  </div>
</section>

<section class="inds" aria-label="Industrias">
  <div class="wrap ind-grid">
    <a class="ind rv" href="casos/aliado-zona-este.html"><span class="label">Movilidad</span><h2>Más conductores registrados, sin perseguir mensajes.</h2><span class="ind-go">Aliado Zona Este →</span><i class="orb"></i></a>
    <a class="ind rv" href="casos/bigs-lawn-service.html"><span class="label">Servicios a domicilio</span><h2>Un precio en cuatro preguntas, en dos idiomas.</h2><span class="ind-go">Big's Lawn Service →</span><i class="orb"></i></a>
    <a class="ind rv" href="#contacto"><span class="label">Tu industria</span><h2>Abogados, contadores, consultorios, talleres: tu negocio sigue.</h2><span class="ind-go">Hablemos →</span><i class="orb"></i></a>
  </div>
</section>

<section class="sec" id="trabajo">
  <div class="wrap sec-head rv"><h2>Trabajo</h2><span class="label">Proyectos en vivo</span></div>

  <article class="wrap case-wrap case">
    <a class="stage bg-orange rv" href="casos/aliado-zona-este.html" aria-label="Proyecto: Aliado Zona Este">
      <div class="browser"><div class="bar"><i></i><i></i><i></i></div><img src="img/aliado-desktop.webp" alt="Aliado Zona Este en computadora" width="1440" height="900" loading="lazy"></div>
      <div class="phone"><img src="img/aliado-movil.webp" alt="Aliado Zona Este en celular" width="780" height="1688" loading="lazy"></div>
    </a>
    <div class="case-info rv">
      <div><p class="case-meta"><b>01</b><span>Movilidad</span><span>Tijuana, Tecate y Rosarito</span></p><h3>Aliado Zona Este</h3></div>
      <div>
        <p>Registro, premios y red de seguridad nocturna para los conductores de un aliado autorizado de DiDi en Tijuana.</p>
        <div class="tags">Sitio web · Agente de IA · Premios · Red de seguridad</div>
        <div class="facts"><div><b>6</b><span>herramientas del agente Zoe</span></div><div><b>24/7</b><span>atención por WhatsApp</span></div><div><b>25</b><span>pruebas automáticas</span></div><div><b>0</b><span>documentos pedidos por chat</span></div></div>
        <div class="case-links"><a class="more" href="casos/aliado-zona-este.html"><span>Ver el proyecto</span><i>→</i></a><a class="live" href="https://didialiadotijuana.com" target="_blank" rel="noopener">didialiadotijuana.com ↗</a></div>
      </div>
    </div>
  </article>

  <article class="wrap case-wrap case">
    <a class="stage bg-green rv" href="casos/bigs-lawn-service.html" aria-label="Proyecto: Big's Lawn Service">
      <div class="browser"><div class="bar"><i></i><i></i><i></i></div><img src="img/bigs/escritorio.webp" alt="Sitio de Big's Lawn Service en computadora, con el estimador de precio" width="1440" height="900" loading="lazy"></div>
      <div class="phone scroller"><div class="screen"><img src="img/bigs/movil-largo.webp" alt="Sitio de Big's Lawn Service en celular" width="600" height="2384" loading="lazy"></div></div>
    </a>
    <div class="case-info rv">
      <div><p class="case-meta"><b>02</b><span>Jardinería</span><span>Salem, Oregon · EE. UU.</span></p><h3>Big's Lawn Service</h3></div>
      <div>
        <p>Sitio bilingüe para una empresa de jardinería y paisajismo: el cliente calcula su precio, reserva y llama en un toque.</p>
        <ul class="case-list">
          <li>Estimador de precio en 4 preguntas, con reserva en línea.</li>
          <li>Una página para cada uno de sus 10 servicios, con fotos de antes y después.</li>
          <li>Sus reseñas reales de Google, con 5 estrellas, a la vista desde el inicio.</li>
          <li>En inglés y español, y un panel propio para que el dueño cambie precios y fotos.</li>
        </ul>
        <div class="tags">Sitio web · Estimador de precios · Reservas · Bilingüe · Protegido por TZANIX</div>
        <div class="facts"><div><b>10</b><span>páginas de servicio</span></div><div><b>4</b><span>preguntas para un precio</span></div><div><b>5.0</b><span>estrellas en Google</span></div><div><b>2</b><span>idiomas, un solo sitio</span></div></div>
        <div class="case-links"><a class="more" href="casos/bigs-lawn-service.html"><span>Ver el proyecto</span><i>→</i></a><a class="live" href="https://bigslawn.com" target="_blank" rel="noopener">bigslawn.com ↗</a></div>
      </div>
    </div>
  </article>
  <article class="wrap case-wrap case">
    <a class="stage bg-tzx rv" href="https://tzanix.com" target="_blank" rel="noopener" aria-label="Proyecto: TZANIX (abre tzanix.com)">
      <div class="browser"><div class="bar"><i></i><i></i><i></i></div><img src="img/tzanix/escritorio.webp" alt="Sitio de TZANIX en computadora" width="1440" height="900" loading="lazy"></div>
      <div class="phone scroller"><div class="screen"><img src="img/tzanix/movil-largo.webp" alt="Sitio de TZANIX en celular" width="600" height="5692" loading="lazy"></div></div>
    </a>
    <div class="case-info rv">
      <div><p class="case-meta"><b>03</b><span>Ciberseguridad</span><span>Marca y sitio web</span></p><h3>TZANIX</h3></div>
      <div>
        <p>Marca y sitio web de una plataforma de ciberseguridad: logotipo, escudo, colores y una página que explica en lenguaje claro cómo protege cada sitio.</p>
        <ul class="case-list">
          <li>Seis capacidades explicadas con cifras medidas en servidores reales.</li>
          <li>Diagrama del recorrido de cada visita, en cuatro etapas.</li>
          <li>Revisión gratis: escribes la dirección de tu sitio y en segundos ves su HTTPS, sus cabeceras de seguridad y si ya usa cifrado post-cuántico.</li>
          <li>Atención por WhatsApp, preguntas frecuentes y servicios para empresas y agencias.</li>
        </ul>
        <div class="tags">Identidad de marca · Sitio web · Revisión de seguridad en vivo · Diagramas</div>
        <div class="facts"><div><b>6</b><span>capacidades explicadas</span></div><div><b>4</b><span>etapas en el diagrama</span></div><div><b>24/7</b><span>vigilando los sitios que entregamos</span></div></div>
        <div class="case-links"><a class="more" href="#tzanix"><span>Ver cómo funciona</span><i>→</i></a><a class="live" href="https://tzanix.com" target="_blank" rel="noopener">tzanix.com ↗</a></div>
      </div>
    </div>
  </article>
</section>

<section class="sec" id="demo">
  <div class="wrap demo">
    <div class="rv">
      <span class="label">Prueba un agente de IA</span>
      <h2 style="margin-top:16px;max-width:13ch">Atiende a tus clientes mientras duermes.</h2>
      <p class="demo-p">Elige un negocio y toca una pregunta. Así responde un agente de Tetl Digital por WhatsApp: con información de tu negocio, a cualquier hora, y pasando a una persona cuando hace falta.</p>
      <div class="chips" id="demo-chips" role="tablist" aria-label="Negocio de ejemplo"></div>
      <p class="demo-note">Demostración guiada con un negocio de ejemplo. Un agente real se entrena con la información de tu negocio.</p>
    </div>
    <div class="phone-chat rv" aria-live="polite">
      <div class="pc-head"><i id="demo-av">T</i><div><b id="demo-name">Taller Ruiz</b><small><span class="dot"></span>Agente de IA · en línea</small></div></div>
      <div class="pc-body" id="demo-body"></div>
      <div class="pc-sugs" id="demo-sugs"></div>
      <form class="pc-input" id="demo-form" hidden><input id="demo-in" placeholder="Escribe tu pregunta" autocomplete="off" maxlength="300"><button class="pill" type="submit" aria-label="Enviar">→</button></form>
    </div>
  </div>
  <script type="application/json" id="demo-data">@@DEMO@@</script>
</section>

<section class="band sec dark" id="tzanix">
  <div class="wrap">
    <div class="rv">
      <img class="tz-logo" src="marca/tzanix/tzanix-logo-crema.png" alt="TZANIX" width="1044" height="493" loading="lazy">
      <span class="label" style="display:block;margin-top:40px">Infraestructura y Defensa</span>
      <h2>Protegemos cada sitio que entregamos.</h2>
      <p>TZANIX es nuestra plataforma de seguridad. Tu página no vive en un hosting compartido con miles de desconocidos: corre en nuestros servidores, y TZANIX revisa cada visita para frenar a los robots y ataques antes de que lleguen, sin molestar a tus clientes.</p>
      <a href="https://tzanix.com" target="_blank" rel="noopener" class="more"><span>Conoce TZANIX en tzanix.com</span><i>↗</i></a>
    </div>
    <ul class="specs rv">
      <li>Servidores propios<span>Sin hosting compartido</span></li>
      <li>Vigilancia<span>24/7, cada visita</span></li>
      <li>Certificado HTTPS<span>Se renueva solo</span></li>
      <li>Copias de seguridad<span>Diarias</span></li>
      <li>Soporte<span>Por WhatsApp</span></li>
    </ul>
    <div class="tzx rv">
      <span class="label">Seis capas, en cada sitio</span>
      <ol class="tzx-grid"><li><i>01</i><b>Vigilante 24/7</b><span>Lee cada visita que llega al servidor y detecta escaneos, robots y quien intenta adivinar contraseñas.</span></li><li><i>02</i><b>Reto silencioso</b><span>A las visitas dudosas les hace una prueba invisible: las personas pasan sin notarlo, los robots no. Sin captchas.</span></li><li><i>03</i><b>Red entre servidores</b><span>Cada servidor que entregamos es un nodo. Cuando uno detecta un ataque, los demás lo confirman y lo frenan también.</span></li><li><i>04</i><b>Límite por visitante</b><span>Quien lanza cientos de peticiones por segundo se frena solo, y tu página sigue rápida para los demás.</span></li><li><i>05</i><b>Google siempre pasa</b><span>Buscadores y vistas previas de WhatsApp o Facebook nunca reciben el reto: tu posicionamiento no se toca.</span></li><li><i>06</i><b>Base blindada</b><span>Servidores propios, HTTPS que se renueva solo, encabezados de seguridad y copias diarias de tus datos.</span></li></ol>
    </div>
    <figure class="arch-wrap rv">
      <figcaption class="label">Cómo viaja cada visita</figcaption>
      <svg class="arch arch-h" viewBox="-14 0 1028 270" role="img" aria-label="Diagrama: cada visita pasa por TZANIX antes de llegar a nuestro servidor y a tu sitio; los ataques se frenan en TZANIX y se avisan a los demás servidores de la red"><path class="ln" d="M175 95 H825"/><path class="ln dash" d="M360 143 V200"/><circle r="5" class="ok"><animateMotion dur="2.4s" repeatCount="indefinite" path="M175 95 H825"/></circle><circle r="5" class="ok"><animateMotion dur="2.4s" begin="1.2s" repeatCount="indefinite" path="M175 95 H825"/></circle><circle r="5" class="bad"><animateMotion dur="1.8s" begin=".6s" repeatCount="indefinite" path="M175 95 H300"/><animate attributeName="opacity" values="1;1;0" keyTimes="0;.75;1" dur="1.8s" begin=".6s" repeatCount="indefinite"/></circle><circle r="4" class="bad"><animateMotion dur="1.8s" begin="1.4s" repeatCount="indefinite" path="M360 143 V200"/></circle><g transform="translate(85 95)"><rect x="-90.0" y="-48.0" width="180" height="96" rx="14" class="n"/><text y="-6" class="t">Visitante</text><text y="18" class="s">Celular o computadora</text></g><g transform="translate(360 95)"><rect x="-95.0" y="-48.0" width="190" height="96" rx="14" class="n acc"/><text y="-6" class="t">TZANIX</text><text y="18" class="s">Vigila · reta · frena</text></g><g transform="translate(640 95)"><rect x="-95.0" y="-48.0" width="190" height="96" rx="14" class="n"/><text y="-6" class="t">Servidor propio</text><text y="18" class="s">HTTPS · respaldos</text></g><g transform="translate(915 95)"><rect x="-85.0" y="-48.0" width="170" height="96" rx="14" class="n"/><text y="-6" class="t">Tu sitio</text><text y="18" class="s">Rápido y en línea</text></g><g transform="translate(360 228)"><rect x="-115.0" y="-28.0" width="230" height="56" rx="14" class="n"/><text y="-6" class="t">Red TZANIX</text><text y="18" class="s">Avisa a los demás servidores</text></g><text x="220" y="70" class="s tiny">tráfico</text><text x="640" y="176" class="s tiny bad-t">solo llega tráfico limpio</text></svg>
      <svg class="arch arch-v" viewBox="0 0 340 664" role="img" aria-label="Diagrama: cada visita pasa por TZANIX antes de llegar a nuestro servidor y a tu sitio"><path class="ln" d="M170 92 V452"/><path class="ln dash" d="M300 198 H318 V622 H300"/><circle r="5" class="ok"><animateMotion dur="2.6s" repeatCount="indefinite" path="M170 92 V452"/></circle><circle r="5" class="ok"><animateMotion dur="2.6s" begin="1.3s" repeatCount="indefinite" path="M170 92 V452"/></circle><circle r="5" class="bad"><animateMotion dur="1.6s" begin=".5s" repeatCount="indefinite" path="M170 92 V180"/><animate attributeName="opacity" values="1;1;0" keyTimes="0;.75;1" dur="1.6s" begin=".5s" repeatCount="indefinite"/></circle><g transform="translate(170 50)"><rect x="-130.0" y="-42.0" width="260" height="84" rx="14" class="n"/><text y="-6" class="t">Visitante</text><text y="18" class="s">Celular o computadora</text></g><g transform="translate(170 198)"><rect x="-130.0" y="-48.0" width="260" height="96" rx="14" class="n acc"/><text y="-6" class="t">TZANIX</text><text y="18" class="s">Vigila · reta · frena</text></g><g transform="translate(170 348)"><rect x="-130.0" y="-48.0" width="260" height="96" rx="14" class="n"/><text y="-6" class="t">Servidor propio</text><text y="18" class="s">HTTPS · respaldos</text></g><g transform="translate(170 500)"><rect x="-130.0" y="-48.0" width="260" height="96" rx="14" class="n"/><text y="-6" class="t">Tu sitio</text><text y="18" class="s">Rápido y en línea</text></g><g transform="translate(170 622)"><rect x="-130.0" y="-28.0" width="260" height="56" rx="14" class="n"/><text y="-6" class="t">Red TZANIX</text><text y="18" class="s">Avisa a los demás servidores</text></g></svg>
    </figure>
    <div class="live-metrics rv" id="metrics" hidden>
      <span class="label">Esta página, medida ahora en tu navegador</span>
      <div class="lm-grid">
        <div><b id="m-load">–</b><span>Carga completa</span></div>
        <div><b id="m-ttfb">–</b><span>Respuesta del servidor</span></div>
        <div><b id="m-kb">–</b><span>Datos transferidos</span></div>
      </div>
    </div>
  </div>
</section>

<section class="sec ding" id="ding">
  <div class="wrap">
    <div class="rv">
      <span class="label">Hecho por Tetl</span>
      <h2>Ding: la mejor combinación, demostrada.</h2>
      <p class="lead">Ding es nuestro optimizador propio. Responde una pregunta: <b>si no te alcanza para todo, ¿qué escoges?</b> Le das tus opciones, lo que cuesta cada una, lo que te deja y tu límite. Ding te dice qué combinación deja más y demuestra que no existe una mejor. Si no lo puede demostrar, te dice cuánto podría faltar como máximo.</p>
      <ul class="ding-usos">
        <li><b>Presupuesto</b><span>Qué campañas pagar con el dinero del mes.</span></li>
        <li><b>Horas</b><span>Qué horarios y zonas trabajar con las horas que tienes, contando bonos.</span></li>
        <li><b>Trabajos</b><span>Qué servicios aceptar en un día para sacar más.</span></li>
        <li><b>Espacio</b><span>Qué productos meter en un pedido o una camioneta.</span></li>
      </ul>
      <p class="ding-no">Ding no traza rutas en el mapa ni reparte a todo tu equipo; para eso usamos otras herramientas.</p>
      <div class="ding-ej">
        <h3>Ejemplo: repartir $18,000 MXN entre 10 campañas</h3>
        <ul>
          <li>Google: "jardinero Tijuana"<span>$6,000</span></li>
          <li>Instagram: reels de corte de pasto<span>$4,200</span></li>
          <li>Facebook: Zona Este<span>$3,500</span></li>
          <li>Facebook: Otay<span>$2,800</span></li>
          <li>WhatsApp: lista de clientes<span>$900</span></li>
          <li>Marketplace<span>$500</span></li>
        </ul>
        <div class="ding-res"><b>207</b><small>clientes estimados con $17,900</small><span class="ding-ok">Óptimo demostrado</span></div>
        <p class="ding-vs">Si solo escoges las campañas más grandes: 175 clientes.</p>
      </div>
    </div>
    <div class="ding-chart rv">
      <span class="label">Prueba con 84 problemas difíciles</span>
      <h3>Óptimos demostrados, de 84</h3>
      <p>Problemas de referencia (Pisinger, 2005), con 10 segundos de límite para cada uno.</p>
      <ul class="ding-bars">
        <li class="me">Ding<span class="bar"><i style="width:96.4%"></i></span><b>81</b></li>
        <li>CP-SAT<span class="bar"><i style="width:75%"></i></span><b>63</b></li>
        <li>HiGHS<span class="bar"><i style="width:69%"></i></span><b>58</b></li>
        <li>OR-Tools<span class="bar"><i style="width:59.5%"></i></span><b>50</b></li>
      </ul>
      <p class="ding-nota">CP-SAT, HiGHS y OR-Tools son herramientas generales que resuelven muchos tipos de problemas. Ding está hecho para este tipo en particular, y por eso gana aquí. Ding resolvió las 84 pruebas en 102 segundos en total; los demás tardaron más de 300.</p>
    </div>
  </div>
</section>

<section class="sec" id="proceso">
  <div class="wrap">
    <div class="sec-head rv"><h2>Proceso</h2><span class="label">De la idea a en línea</span></div>
    <div class="steps rv">
      <div class="step"><figure class="step-foto"><img src="img/gente/platica-640.webp" srcset="img/gente/platica-640.webp 640w, img/gente/platica-1200.webp 1200w" sizes="(max-width:560px) 92vw, (max-width:900px) 46vw, 24vw" alt="Dos personas platicando de su negocio frente a una laptop en un café" width="1200" height="900" loading="lazy"></figure><span class="n">01</span><h3>Plática</h3><p>Entendemos tu negocio, a quién le vendes y qué debe lograr la página.</p></div>
      <div class="step"><figure class="step-foto"><img src="img/gente/diseno-640.webp" srcset="img/gente/diseno-640.webp 640w, img/gente/diseno-1200.webp 1200w" sizes="(max-width:560px) 92vw, (max-width:900px) 46vw, 24vw" alt="Laptop con el diseño de una página de Tetl proyectado en una pantalla transparente" width="1200" height="900" loading="lazy"></figure><span class="n">02</span><h3>Diseño</h3><p>Te mostramos cómo se verá en celular y computadora antes de programar.</p></div>
      <div class="step"><figure class="step-foto"><img src="img/gente/desarrollo-640.webp" srcset="img/gente/desarrollo-640.webp 640w, img/gente/desarrollo-1200.webp 1200w" sizes="(max-width:560px) 92vw, (max-width:900px) 46vw, 24vw" alt="Programador construyendo la página en su laptop" width="1200" height="900" loading="lazy"></figure><span class="n">03</span><h3>Desarrollo</h3><p>La construimos a la medida y la conectamos a TZANIX.</p></div>
      <div class="step"><figure class="step-foto"><img src="img/gente/lanzamiento-640.webp" srcset="img/gente/lanzamiento-640.webp 640w, img/gente/lanzamiento-1200.webp 1200w" sizes="(max-width:560px) 92vw, (max-width:900px) 46vw, 24vw" alt="La página terminada en la pantalla de la laptop, lista para publicarse" width="1200" height="900" loading="lazy"></figure><span class="n">04</span><h3>Lanzamiento</h3><p>Publicamos con tu dominio y nos quedamos cuidándola contigo.</p></div>
    </div>
  </div>
</section>

<section class="sec" id="empezar">
  <div class="wrap">
    <div class="sec-head rv"><h2>Elige cómo empezar</h2><span class="label">Tres caminos, un solo equipo</span></div>
    <div class="paths">
      <article class="path rv"><span class="chip">Punto de partida</span><h3>Diagnóstico gratis</h3><p>Revisamos tu página, tu ficha de Google, tus anuncios y cómo te contactan tus clientes. Te entregamos qué te está costando clientes y qué arreglar primero.</p><b>Ideal si no sabes por dónde empezar</b><a class="pill" href="#contacto" data-interes="Diagnóstico gratis">Pedir diagnóstico</a></article>
      <article class="path rv"><span class="chip">Por proyecto</span><h3>Lo construimos</h3><p>Página web, agente de IA, tablero de seguimiento o Ding, hecho a la medida. Cotización cerrada: 50% al iniciar y 50% al entregar.</p><b>Ideal si ya sabes lo que necesitas</b><a class="pill light" href="#contacto" data-interes="Página web nueva">Cotizar proyecto</a></article>
      <article class="path hot rv"><span class="chip">Cada mes</span><h3>Nos quedamos contigo</h3><p>Alojamiento con TZANIX, cambios, publicidad, visibilidad en IA y tu reporte de resultados. Tu negocio crece mes con mes sin que te preocupes por la parte técnica.</p><b>Ideal para crecer sin contratar a nadie</b><a class="pill light" href="#contacto" data-interes="Plan mensual">Hablemos del plan</a></article>
    </div>
  </div>
</section>

@@COTIZADOR@@    <div class="terms rv" style="margin-top:clamp(36px,4vw,56px)">
      <div><b>Revisión gratis</b>10 minutos para revisar tu página o tu ficha de Google y decirte qué mejorar.</div>
      <div><b>Cotización cerrada</b>Sabes exactamente qué incluye y cuánto cuesta antes de empezar.</div>
      <div><b>Forma de pago</b>50% de anticipo y 50% al entregar.</div>
      <div><b>Publicidad y WhatsApp</b>Lo que inviertes en anuncios se paga directo a Meta o Google, y te explicamos todo en la cotización.</div>
      <div><b>Recomienda y gana</b>Te regalamos un mes gratis por cada cliente que nos recomiendes.</div>
      <div><b>Todo incluido</b>Diseño, dominio, HTTPS, servidor y la protección de TZANIX.</div>
    </div>
  </div>
</section>

<section class="sec" id="nosotros" style="padding-top:0">
  <div class="wrap">
    <div class="sec-head rv"><h2>Nosotros</h2><span class="label">Tetl Digital</span></div>
    <div class="about">
      <div class="rv">
        <p class="story"><b>Tetl Digital</b> es un equipo que construye sus propias herramientas, para que tu negocio no dependa de nadie más.</p>
        <p class="sub">Hacemos nuestras propias herramientas porque una página rápida y segura no se logra con plantillas, sino tallando cada detalle y controlando toda la infraestructura.</p>
      </div>
      <div class="tools rv">
        <a href="#ding"><b>Ding</b><span>Optimizador que demuestra sus respuestas</span></a>
        <a href="#tzanix"><b>TZANIX</b><span>Seguridad y monitoreo 24/7</span></a>
        <a href="#" data-repo="aether"><b>Aether Core</b><span>Motor de detección, código abierto</span></a>
      </div>
    </div>
    <div class="principles">
      <div class="principle rv"><svg viewBox="0 0 28 28" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><path d="M5 23 L19 9 M17 5 L23 11 L19 15 L13 9 Z"/></svg><div><h3>Tallado a mano</h3><p>Sin plantillas. Cada página se diseña y se programa para un solo negocio.</p></div></div>
      <div class="principle rv"><svg viewBox="0 0 28 28" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><path d="M4 22 H24 M7 22 V12 M14 22 V12 M21 22 V12 M4 12 L14 5 L24 12 Z"/></svg><div><h3>Hecho para durar</h3><p>Código limpio y ligero que no se rompe con cada actualización.</p></div></div>
      <div class="principle rv"><svg viewBox="0 0 28 28" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><path d="M14 3 L23 7 V13 C23 19 19 23 14 25 C9 23 5 19 5 13 V7 Z M10 14 L13 17 L18 11"/></svg><div><h3>Blindado</h3><p>TZANIX vigila cada sitio desde el primer día, no como un extra.</p></div></div>
    </div>
  </div>
</section>

<section class="diag">
  <div class="wrap"><div class="diag-grid">
    <div class="rv">
      <span class="label">Diagnóstico gratis</span>
      <h2>¿Listo para dejar de perder clientes?</h2>
      <p>Deja de adivinar qué está fallando. Revisamos tu página, tus anuncios y tu WhatsApp, y te entregamos un plan claro de qué arreglar primero. Sin costo y sin compromiso.</p>
      <a class="pill" href="#contacto" data-interes="Diagnóstico gratis">Pedir diagnóstico gratis</a>
    </div>
    <figure class="diag-foto rv"><img class="diag-img" src="img/gente/ia-mano-640.webp" srcset="img/gente/ia-mano-640.webp 640w, img/gente/ia-mano-1200.webp 1200w" sizes="(max-width:900px) 92vw, 44vw" alt="Mano tocando una pantalla transparente con un mensaje de cliente y un mapa de conexiones" width="1200" height="1500" loading="lazy"></figure>
  </div></div>
</section>

<section class="sec">
  <div class="wrap faq">
    <h2 class="rv">Preguntas frecuentes</h2>
    <div class="acc small rv" data-acc>
      <details><summary>¿Cuánto cuesta trabajar con Tetl Digital? <span class="chev"></span></summary><div class="body">Depende de lo que necesites. Platicamos de tu negocio y te mandamos una <a href="#contacto">cotización</a> clara y cerrada antes de empezar, sin letras chiquitas.</div></details>
      <details><summary>¿Qué incluye? <span class="chev"></span></summary><div class="body">Diseño, programación, dominio configurado, certificado HTTPS, hosting en nuestros servidores y la protección de TZANIX. No tienes que contratar nada por separado.</div></details>
      <details><summary>¿Cuánto tarda? <span class="chev"></span></summary><div class="body">Te damos una fecha de entrega al cotizar, según el alcance. Durante el desarrollo ves avances reales, no solo promesas.</div></details>
      <details><summary>¿Puedo cambiar textos y fotos después? <span class="chev"></span></summary><div class="body">Sí. Nos mandas el cambio por WhatsApp y lo hacemos, o te dejamos un panel para que tú lo edites.</div></details>
      <details><summary>Ya tengo página, ¿la pueden mejorar? <span class="chev"></span></summary><div class="body">La revisamos, te decimos qué la está frenando y la rehacemos o la pasamos a nuestra infraestructura sin que pierdas tu dominio.</div></details>
      <details><summary>¿Puedo contratar solo el servidor o el mantenimiento? <span class="chev"></span></summary><div class="body">Sí. Rentamos servidores para tu sitio o cuidamos el que ya tienes, con monitoreo de TZANIX, actualizaciones y respaldos.</div></details>
      <details><summary>¿Trabajan con clientes en Estados Unidos? <span class="chev"></span></summary><div class="body">Sí. Big's Lawn Service está en Oregon. Trabajamos a distancia por videollamada y WhatsApp, en español o inglés.</div></details>
      <details><summary>¿Hacen bots y sistemas, no solo páginas? <span class="chev"></span></summary><div class="body">Sí. Como en Aliado Zona Este: agentes de IA para WhatsApp, paneles internos y lectores de reportes conectados a tu página.</div></details>
    </div>
  </div>
</section>

<section class="foot-cta" id="contacto">
  <div class="wrap">
    <h2 class="rv">Hablemos</h2>
    <div class="contact-grid">
      <div class="rv" style="display:flex;flex-direction:column">
        <p class="lead">Cuéntanos de tu negocio y te respondemos el mismo día.</p>
        <div class="direct"><a data-correo href="#"></a><a data-tel href="#"></a></div>
        <a class="pill wa-btn" data-wa href="#form">Escríbenos por WhatsApp</a>
      </div>
      <form id="form" class="rv">
        <div class="field"><label for="f-nombre">Nombre</label><input id="f-nombre" name="nombre" required autocomplete="name"></div>
        <div class="field"><label for="f-negocio">Negocio</label><input id="f-negocio" name="negocio" required autocomplete="organization"></div>
        <div class="interes" role="radiogroup" aria-labelledby="f-int"><p id="f-int">¿Qué te interesa?</p><div class="opts"><label><input type="radio" name="tipo" value="Diagnóstico gratis" checked><span>Diagnóstico gratis</span></label><label><input type="radio" name="tipo" value="Página web nueva"><span>Página web nueva</span></label><label><input type="radio" name="tipo" value="Rehacer mi página"><span>Rehacer mi página</span></label><label><input type="radio" name="tipo" value="Agente de IA"><span>Agente de IA</span></label><label><input type="radio" name="tipo" value="Manejo de publicidad"><span>Manejo de publicidad</span></label><label><input type="radio" name="tipo" value="Visibilidad en IA"><span>Visibilidad en IA</span></label><label><input type="radio" name="tipo" value="Seguimiento de clientes"><span>Seguimiento de clientes</span></label><label><input type="radio" name="tipo" value="Alojamiento con TZANIX"><span>Alojamiento con TZANIX</span></label><label><input type="radio" name="tipo" value="Administración y cambios"><span>Administración y cambios</span></label><label><input type="radio" name="tipo" value="Plan mensual"><span>Plan mensual</span></label><label><input type="radio" name="tipo" value="Aún no estoy seguro"><span>Aún no estoy seguro</span></label></div></div>
        <div class="field"><label for="f-detalle">Cuéntanos de tu negocio (opcional)</label><textarea id="f-detalle" name="detalle" rows="3" maxlength="600"></textarea></div>
        <div class="form-foot"><small id="note">Sin compromiso. Al enviar aceptas nuestro <a href="aviso-de-privacidad.html">aviso de privacidad</a>.</small><button class="pill" type="submit">Enviar solicitud</button></div>
      </form>
    </div>
  </div>
</section>
</main>
'''

lawn_js = '''</body>
</html>
'''

html = head("Tetl Digital · Páginas web, servidores e IA",
            "Tetl Digital: diseño y desarrollo web, renta y cuidado de servidores, agentes de IA y campañas publicitarias con IA, protegido 24/7 por TZANIX.",
            "", css + "<style>" + figuras.CSS + "</style>\n") + nav("", True) + body + footer("", True) + lawn_js
html = html.replace('<body>', '<body class="home">', 1)
html = html.replace('@@SERVICIOS@@', figuras.html())
html = html.replace('@@COTIZADOR@@', cotizador.html())
html = html.replace('</style>', cotizador.CSS + '</style>', 1)
html = html.replace('@@DEMO@@', open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'demo.json')).read())
open(B + 'index.html', 'w').write(html)
print(len(html))
