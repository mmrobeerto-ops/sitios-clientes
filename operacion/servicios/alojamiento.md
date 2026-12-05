# Alojamiento con TZANIX

**Qué incluye:** la página vive en nuestro servidor (`sitios-sfo`), con HTTPS, cabeceras de seguridad, límite de
velocidad contra ataques, reto silencioso de TZANIX y copia de seguridad diaria (14 días).
Dominio: se cobra al cliente por año, lo que cuesta más un cargo de gestión.

## Alta
Se hace sola al publicar la página (ver [pagina-web.md](pagina-web.md), paso 5). Revisa con el diagnóstico.

## Cada mes (10 minutos para todos los clientes juntos)
```bash
bash /root/sitios-clientes/deploy/servidor/diagnostico.sh
apt update && apt upgrade -y          # de noche; después vuelve a correr el diagnóstico
```
- Visitas del mes por cliente (para su reporte): `python3 /root/sitios-clientes/deploy/servidor/visitas.py SLUG 30`
- Revisa que ningún dominio venza en los próximos 60 días (anótalo en la ficha del cliente).

## Si el cliente se va
Le entregas su contenido (su repo) y una copia de sus datos (`/var/backups/sitios/SLUG`). Después:
quita su `sitio-SLUG` de nginx y su servicio. Pídele a Claude el paso a paso para hacerlo sin tocar a los demás.
