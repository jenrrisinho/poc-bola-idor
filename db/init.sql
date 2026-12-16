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
