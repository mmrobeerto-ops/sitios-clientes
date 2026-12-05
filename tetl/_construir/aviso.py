"""Aviso de privacidad de Tetl Digital (tetl/sitio/aviso-de-privacidad.html). Lo traduce i18n.py."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from partials import head, nav, footer, B

css = '''<style>
.legal-doc{padding-top:clamp(64px,9vw,136px);padding-bottom:clamp(64px,8vw,120px)}
.legal-doc h1{margin-top:20px;font-size:clamp(40px,5.4vw,84px)}
.legal-doc .lead{margin-top:24px;max-width:52ch;color:var(--ink-2)}
.legal-doc .txt{max-width:68ch;margin-top:clamp(40px,5vw,64px)}
.legal-doc h2{font-size:clamp(22px,2vw,28px);font-weight:500;letter-spacing:-.02em;margin-top:44px}
.legal-doc p,.legal-doc li{color:var(--ink-2);margin-top:14px;line-height:1.65}
.legal-doc ul{padding-left:20px}
.legal-doc a{color:var(--ink);text-decoration:underline;text-underline-offset:3px}
</style>
'''

body = '''
<main id="top">
<article class="wrap legal-doc">
  <span class="label">Legal</span>
  <h1>Aviso de privacidad</h1>
  <p class="lead">Cuidamos tus datos igual que cuidamos los sitios de nuestros clientes. Aquí te explicamos qué datos pedimos, para qué y cómo puedes pedirnos que los cambiemos o los borremos.</p>
  <div class="txt">
    <h2>Quién es responsable de tus datos</h2>
    <p>Tetl Digital, con domicilio en Tijuana, Baja California, México, es responsable del uso y protección de los datos personales que nos compartes en este sitio, por WhatsApp o por correo.</p>

    <h2>Qué datos pedimos</h2>
    <ul>
      <li>Tu nombre y el nombre de tu negocio.</li>
      <li>Tu teléfono o correo, si nos escribes por WhatsApp o por correo.</li>
      <li>El servicio que te interesa y lo que nos cuentes de tu negocio.</li>
    </ul>
    <p>No pedimos datos sensibles, financieros ni de salud en este sitio.</p>

    <h2>Para qué los usamos</h2>
    <ul>
      <li>Responder tu mensaje y darte el diagnóstico o la cotización que pediste.</li>
      <li>Darte el servicio que contrates y avisarte de lo relacionado con él.</li>
    </ul>
    <p>No vendemos ni rentamos tus datos, y no los usamos para publicidad de terceros.</p>

    <h2>Con quién se comparten</h2>
    <p>Solo con los servicios necesarios para atenderte: WhatsApp (Meta) o tu proveedor de correo cuando eliges escribirnos por ahí. Este sitio corre en nuestros propios servidores.</p>

    <h2>Datos técnicos y cookies</h2>
    <p>Como cualquier servidor, el nuestro registra por un tiempo limitado datos técnicos de cada visita (dirección IP, navegador y página visitada) para protegerlo con TZANIX y contar visitas. Usamos una cookie técnica para distinguir personas de robots. No usamos cookies de publicidad.</p>

    <h2>Tus derechos (ARCO)</h2>
    <p>Puedes pedirnos en cualquier momento acceder a tus datos, corregirlos, borrarlos u oponerte a su uso. Escríbenos desde la <a href="index.html#contacto">sección de contacto</a> o por WhatsApp con tu nombre y lo que necesitas, y te respondemos en un plazo máximo de 20 días hábiles.</p>

    <h2>Cambios a este aviso</h2>
    <p>Si cambiamos este aviso, publicaremos la nueva versión en esta misma página.</p>
    <p>Última actualización: diciembre de 2026.</p>
  </div>
</article>
</main>
'''

html = head("Aviso de privacidad · Tetl Digital",
            "Qué datos pide Tetl Digital, para qué los usa y cómo ejercer tus derechos ARCO.",
            "", css) + nav("", False) + body + footer("", False) + "</body>\n</html>\n"
open(B + 'aviso-de-privacidad.html', 'w').write(html)
print(len(html))
