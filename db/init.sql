-- Datos FICTICIOS para la PoC. Este script crea las tablas desde cero:
-- lo usa PostgreSQL al iniciar y la API en POST /reset.
-- Los ids son secuenciales a propósito, para mostrar la enumeración (T1, sección 3.8).

DROP TABLE IF EXISTS tickets, movimientos, cuentas, documentos, usuarios CASCADE;

CREATE TABLE usuarios (
  sub    TEXT PRIMARY KEY,
  nombre TEXT NOT NULL,
  rol    TEXT NOT NULL CHECK (rol IN ('cliente', 'soporte')),
  org    TEXT NOT NULL,
  status TEXT NOT NULL CHECK (status IN ('activo', 'suspendido'))
);

CREATE TABLE documentos (
  id        SERIAL PRIMARY KEY,
  owner     TEXT NOT NULL REFERENCES usuarios(sub),
  org       TEXT NOT NULL,
  status    TEXT NOT NULL CHECK (status IN ('borrador', 'enviado', 'cerrado')),
  titulo    TEXT NOT NULL,
  contenido TEXT NOT NULL
);

CREATE TABLE cuentas (
  id     SERIAL PRIMARY KEY,
  owner  TEXT NOT NULL REFERENCES usuarios(sub),
  org    TEXT NOT NULL,
  status TEXT NOT NULL CHECK (status IN ('activa', 'cerrada')),
  alias  TEXT NOT NULL,
  saldo  NUMERIC(12, 2) NOT NULL
);

-- El dueño y la organización de un movimiento son los de su cuenta.
CREATE TABLE movimientos (
  id          SERIAL PRIMARY KEY,
  cuenta_id   INT NOT NULL REFERENCES cuentas(id) ON DELETE CASCADE,
  fecha       DATE NOT NULL,
  descripcion TEXT NOT NULL,
  monto       NUMERIC(12, 2) NOT NULL
);

-- Ticket de soporte sobre un recurso. Para un movimiento vale el ticket de su cuenta.
CREATE TABLE tickets (
  id         SERIAL PRIMARY KEY,
  soporte    TEXT NOT NULL REFERENCES usuarios(sub),
  tipo       TEXT NOT NULL CHECK (tipo IN ('documento', 'cuenta')),
  recurso_id INT NOT NULL,
  estado     TEXT NOT NULL CHECK (estado IN ('abierto', 'cerrado'))
);

INSERT INTO usuarios VALUES
  ('ana',   'Ana (cliente)',            'cliente', 'norte', 'activo'),
  ('beto',  'Beto (cliente)',           'cliente', 'norte', 'activo'),
  ('carla', 'Carla (soporte)',          'soporte', 'norte', 'activo'),
  ('fabio', 'Fabio (cliente suspendido)', 'cliente', 'norte', 'suspendido'),
  ('diego', 'Diego (cliente)',          'cliente', 'sur',   'activo'),
  ('elena', 'Elena (soporte)',          'soporte', 'sur',   'activo');

INSERT INTO documentos (owner, org, status, titulo, contenido) VALUES
  ('ana',   'norte', 'borrador', 'Solicitud de préstamo',   'Monto solicitado: 5000'),     -- 1 (o1 del T1)
  ('beto',  'norte', 'borrador', 'Declaración de ingresos', 'Ingresos mensuales: 3200'),   -- 2 (o2 del T1)
  ('ana',   'norte', 'enviado',  'Reclamo de cargo',        'Cargo no reconocido'),        -- 3
  ('ana',   'norte', 'cerrado',  'Contrato de cuenta',      'Contrato firmado'),           -- 4
  ('diego', 'sur',   'borrador', 'Solicitud de tarjeta',    'Límite solicitado: 2000'),    -- 5
  ('fabio', 'norte', 'borrador', 'Actualización de datos',  'Nueva dirección');            -- 6

INSERT INTO cuentas (owner, org, status, alias, saldo) VALUES
  ('ana',   'norte', 'activa',  'Ahorros Ana',    1500.00),   -- 1
  ('beto',  'norte', 'activa',  'Sueldo Beto',    2300.50),   -- 2
  ('diego', 'sur',   'activa',  'Corriente Diego', 800.00),   -- 3
  ('ana',   'norte', 'cerrada', 'Antigua Ana',       0.00);   -- 4

INSERT INTO movimientos (cuenta_id, fecha, descripcion, monto) VALUES
  (1, '2026-12-01', 'Depósito de sueldo',  1200.00),   -- 1
  (1, '2026-12-05', 'Pago de luz',          -85.40),   -- 2
  (2, '2026-12-03', 'Transferencia',       -300.00),   -- 3
  (3, '2026-12-04', 'Compra en tienda',     -45.90);   -- 4

INSERT INTO tickets (soporte, tipo, recurso_id, estado) VALUES
  ('carla', 'documento', 1, 'abierto'),   -- Carla puede leer el documento 1 (P3)
  ('carla', 'documento', 2, 'cerrado'),   -- ticket cerrado: no da acceso
  ('elena', 'documento', 2, 'abierto'),   -- Elena es de 'sur' y el documento de 'norte': P6 deniega
  ('carla', 'cuenta',    1, 'abierto');   -- da lectura de la cuenta 1 y de sus movimientos

-- ---------------------------------------------------------------------------
-- Datos FICTICIOS adicionales para la medición (pruebas/medir.py).
-- Se generan con aritmética fija (sin azar): el resultado es siempre el mismo.
-- No tocan las filas de arriba: los usuarios originales no reciben recursos ni tickets nuevos.
-- ---------------------------------------------------------------------------

-- Usuarios u07 a u40 (34): tercera organización 'centro'.
--   soporte si i es múltiplo de 5 (u10, u15, ..., u40); los demás, cliente.
--   suspendido si i es múltiplo de 7 (u07, u14, u21, u28, u35).
INSERT INTO usuarios (sub, nombre, rol, org, status)
SELECT 'u' || lpad(i::text, 2, '0'),
       'Usuario ficticio ' || i,
       CASE WHEN i % 5 = 0 THEN 'soporte' ELSE 'cliente' END,
       (ARRAY['norte', 'sur', 'centro'])[i % 3 + 1],
       CASE WHEN i % 7 = 0 THEN 'suspendido' ELSE 'activo' END
FROM generate_series(7, 40) AS i;

-- Clientes nuevos numerados desde 0 (k), para repartirles recursos.
CREATE TEMP VIEW clientes_nuevos AS
  SELECT sub, org, row_number() OVER (ORDER BY sub) - 1 AS k
  FROM usuarios WHERE rol = 'cliente' AND sub LIKE 'u%';
CREATE TEMP VIEW soportes_nuevos AS
  SELECT sub, row_number() OVER (ORDER BY sub) - 1 AS k
  FROM usuarios WHERE rol = 'soporte' AND sub LIKE 'u%';

-- Documentos 7 a 206 (200). La organización es la de su dueño.
INSERT INTO documentos (owner, org, status, titulo, contenido)
SELECT c.sub, c.org,
       (ARRAY['borrador', 'enviado', 'cerrado'])[(g / 2) % 3 + 1],
       'Documento ficticio ' || g, 'Contenido de prueba ' || g
FROM generate_series(1, 200) AS g
JOIN clientes_nuevos c ON c.k = (g * 7) % (SELECT count(*) FROM clientes_nuevos)
ORDER BY g;

-- Cuentas 5 a 64 (60): cerrada si g es múltiplo de 5.
INSERT INTO cuentas (owner, org, status, alias, saldo)
SELECT c.sub, c.org,
       CASE WHEN g % 5 = 0 THEN 'cerrada' ELSE 'activa' END,
       'Cuenta ficticia ' || g, (g * 137) % 5000 + 0.50
FROM generate_series(1, 60) AS g
JOIN clientes_nuevos c ON c.k = (g * 11) % (SELECT count(*) FROM clientes_nuevos)
ORDER BY g;

-- Movimientos 5 a 154 (150), repartidos entre las cuentas nuevas (5 a 64).
INSERT INTO movimientos (cuenta_id, fecha, descripcion, monto)
SELECT 5 + (g * 13) % 60, DATE '2026-11-01' + g % 45, 'Movimiento ficticio ' || g, (g * 53) % 400 - 200
FROM generate_series(1, 150) AS g
ORDER BY g;

-- Tickets 5 a 84 (80) de los soportes nuevos: 3 de cada 4 sobre documentos y 1 sobre cuentas;
-- cerrado si g es múltiplo de 3. El recurso no se elige por organización, así que muchos
-- tickets cruzan organizaciones (P6).
INSERT INTO tickets (soporte, tipo, recurso_id, estado)
SELECT s.sub,
       CASE WHEN g % 4 = 0 THEN 'cuenta' ELSE 'documento' END,
       CASE WHEN g % 4 = 0 THEN 5 + (g * 3) % 60 ELSE 7 + (g * 17) % 200 END,
       CASE WHEN g % 3 = 0 THEN 'cerrado' ELSE 'abierto' END
FROM generate_series(1, 80) AS g
JOIN soportes_nuevos s ON s.k = g % (SELECT count(*) FROM soportes_nuevos)
ORDER BY g;

DROP VIEW clientes_nuevos, soportes_nuevos;
