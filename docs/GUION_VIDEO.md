# Guion del video demo (≈ 12 minutos)

Antes de grabar:

```powershell
wsl -d Ubuntu -- bash -c 'cd "/mnt/c/Users/User/Desktop/Seguridad de Software/Trabajo 1 y 2/T2/poc" && docker compose up -d && bash pruebas/humo.sh'
```

Abrir en el navegador: pestaña 1 `http://localhost:8001`, pestaña 2 `http://localhost:8003`. En VS Code: `api/app.py`, `opa/policy.rego`, `README.md` (sección «Resultados medidos») y `resultados/falla_opa.txt`. Pulsar «Reiniciar datos» antes de empezar.

**C** = Carlos, **A** = Anderson. Si uno graba solo, lee ambas partes.

---

## 1. Presentación (0:00 a 0:45) · C

Pantalla: README del repositorio.

> Somos Carlos Santana y Anderson Aguilar, del curso de Seguridad de Software. Nuestro caso es BOLA o IDOR: una API que comprueba quién eres, pero no si el objeto que pides es tuyo. Es el riesgo número uno del OWASP API Top 10. En el T1 diseñamos un modelo de autorización contextual; en este T2 lo implementamos, lo rompimos y lo reparamos, y medimos el resultado.

## 2. Arquitectura (0:45 a 2:00) · C

Pantalla: tabla de puertos del README y `docker-compose.yml`.

> La misma API corre en tres versiones. En el puerto 8001 solo valida el token: es la versión vulnerable, nuestra línea base. En el 8002 agrega roles, es decir RBAC. En el 8003 cada solicitud pasa por un PEP, que reúne los atributos de la base de datos y le pregunta a OPA, el motor de políticas. OPA aplica las reglas P1 a P6 con «la denegación prevalece». Todo corre en Docker, solo en 127.0.0.1 y con datos ficticios.

## 3. The Break (2:00 a 4:00) · C

Pantalla: pestaña 8001 (se ve el banner rojo).

1. Elegir `diego`, «Iniciar sesión». Señalar «Mis recursos».
   > Diego es cliente de la organización sur. Su único documento es el 5.
2. Panel 2: `GET /documentos/1`, «Enviar».
   > Diego cambia el número en la URL y pide el documento 1. La API responde 200 y le entrega el préstamo de Ana, de otra organización, con el monto. Eso es BOLA.
3. Panel 4: «Enumeración de ids 1 a 10».
   > Con ids secuenciales, recorrerlos es trivial: en none y en rbac obtiene cinco documentos ajenos. RBAC no ayuda, porque Diego sí tiene el rol que permite leer documentos. Es nuestro Teorema 1: RBAC puro no previene BOLA.

## 4. The Repair (4:00 a 6:30) · C

Pantalla: pestaña 8003.

1. Mismo `GET /documentos/1` con diego: **404**.
   > La versión segura responde 404, igual que a un documento inexistente, para no revelar que existe.
2. Escenarios rápidos, uno por uno (cada uno compara los tres puertos):
   - «beto borra el documento 1» → none y rbac 200; hybrid 404. *No es dueño (P1, P2).*
   - «elena con ticket de otra org» → hybrid 404. *Tiene un ticket abierto, que daría permiso por P3, pero es de otra organización: P6 deniega y la denegación prevalece.*
   - «fabio suspendido» → hybrid 403. *Es el dueño, pero está suspendido: P4.*
   - «ana modifica el documento cerrado 4» → hybrid 403. *Es la dueña, pero un documento cerrado no se modifica: P5.*
   > Cuando el usuario es dueño respondemos 403; cuando no lo es, 404.
3. Enumeración de diego en 8003: solo el id 5, el suyo, da 200.
   > Lo legítimo sigue funcionando.

## 5. Cómo funciona por dentro (6:30 a 8:30) · C

Pantalla: VS Code.

- `api/app.py`, función `recurso`:
  > Todas las rutas con id pasan por esta única función, el PEP. Primero valida el JWT (firma RS256, expiración, emisor y audiencia); si falla, 401. Después lee de la base de datos el dueño, la organización y el estado del recurso: los atributos nunca vienen de la petición. Luego llama a `decidir`.
- `decidir`:
  > En el modo hybrid envía esos atributos a OPA. Si OPA no responde, devolvemos 503: ante la duda, se deniega.
- `opa/policy.rego`:
  > P1 a P3 son permisos; P4 a P6 son denegaciones. `allow` solo es verdadero si no hay ninguna denegación y hay al menos un permiso. La respuesta incluye las reglas que aplicaron, y eso queda en el registro.
- `resultados/falla_opa.txt`:
  > Lo probamos apagando OPA: todas las solicitudes dieron 503, incluso las de la dueña. Nunca se permite por defecto.

## 6. Validación (8:30 a 10:30) · A

Pantalla: README, sección «Resultados medidos», y `resultados/validacion/comparacion.png`.

> Para medir sin hacernos trampa, yo escribí la referencia Π*, es decir, lo que debería pasar en cada solicitud, solo a partir de las reglas de negocio y de los datos, sin ver la política ni el código. Generamos 9000 combinaciones distintas de usuario, recurso y acción, y las enviamos a las tres versiones.
>
> Contamos solo las acciones que existen: 5782 no autorizadas y 605 legítimas. La versión vulnerable no bloquea ninguna. RBAC bloquea solo el 13,5 %. La versión híbrida bloquea las 5782 y deja pasar las 605: E y L del 100 %. Con Wilson al 95 %, la efectividad es al menos 99,93 %, y McNemar confirma que la diferencia no es casual. La cobertura es de 6 de 6 rutas, y el costo es de 9,2 milisegundos más en el percentil 95.

## 7. Componente de IA (10:30 a 11:30) · A

Pantalla: `resultados/ia/hybrid/alertas.csv`.

> Agregamos un Isolation Forest que lee los registros de decisiones: cuántos recursos ajenos pide un usuario en 60 segundos, cuántas denegaciones recibe, si cruza de organización. Detectó la enumeración de Diego, las escrituras de Beto y el cruce de Elena, con 46 aciertos de 49. Falló con Fabio, el usuario suspendido, porque su comportamiento parece normal. Pero a Fabio igual lo bloqueó P4. Por eso la IA solo recomienda: nunca decide un acceso ni cambia una política.

## 8. Cierre (11:30 a 12:00) · C o A

> En resumen: RBAC no basta contra BOLA. La autorización por objeto y contexto, aplicada en un único punto y con «la denegación prevalece», bloqueó todos los accesos indebidos sin romper los legítimos. Como límites quedan el login simulado, la falta de límite de tasa y la revocación de tokens, que dejamos documentados como riesgo residual. Todo es reproducible desde el repositorio.

---

## Chuleta para preguntas sobre el código

| Pregunta | Respuesta corta |
|---|---|
| ¿Por qué 404 y no 403 a un ajeno? | Para no confirmar que el objeto existe (evita enumeración); al dueño sí se le dice 403. |
| ¿De dónde salen los atributos? | Del token verificado (`sub`) y de la base de datos (`SQL_RECURSO`); nunca del cuerpo ni de la URL. |
| ¿Qué pasa si OPA cae? | `decidir` devuelve `None` → 503 y se registra `error_pdp`. |
| ¿Por qué movimientos no tienen PATCH ni DELETE? | Son solo lectura; heredan dueño, organización y ticket de su cuenta. |
| ¿Cómo sabe Π* qué es legítimo? | `scripts/pi_estrella.py`, función `decide`: aplica R1, P1 a P3 y luego P4 a P6 sobre los datos de `init.sql`. Es la misma lógica escrita aparte, por otra persona y en otro lenguaje. |
| ¿Por qué se excluyen los 405? | Son acciones que no existen para ese tipo de recurso; no son ni ataques ni accesos legítimos. |
| ¿Por qué ids secuenciales? | A propósito, para mostrar la enumeración. La defensa es la autorización, no esconder el id. |
| ¿Qué hace `/reset`? | Recarga los datos ficticios. Solo existe con `ALLOW_RESET=1`; es para la demo y las mediciones. |
| ¿Cómo se usó IA generativa? | Como apoyo para programar y redactar. Lo revisamos todo y los números salen de ejecutar la PoC. |
