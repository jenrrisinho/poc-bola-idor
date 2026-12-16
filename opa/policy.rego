# Política de autorización contextual (T2/REGLAS.md, sección 2).
# A(u, r, a, c) = 1 solo si pasa R1, aplica algún permiso (P1-P3)
# y no aplica ninguna denegación (P4-P6 o atributos faltantes).
package authz

# R1 (L1): permisos de cada rol por tipo de recurso (RBAC).
pa := {
	"cliente": {
		"documento": {"leer", "modificar", "eliminar"},
		"cuenta": {"leer", "modificar"},
		"movimiento": {"leer"},
	},
	"soporte": {
		"documento": {"leer"},
		"cuenta": {"leer"},
		"movimiento": {"leer"},
	},
}

rol_ok if {
	some rol in input.user.roles
	input.action in pa[rol][input.resource.type]
}

own if input.resource.owner == input.user.sub

# L4: si falta un atributo, se deniega.
completo if {
	input.user.sub
	input.user.org
	input.user.status
	input.action
	input.resource.type
	input.resource.owner
	input.resource.org
}

# L2: políticas de permiso.
permisos contains "P1" if {
	own
	input.action in {"leer", "modificar"}
}

permisos contains "P2" if {
	own
	input.action == "eliminar"
	input.resource.status == "borrador"
}

permisos contains "P3" if {
	"soporte" in input.user.roles
	input.action == "leer"
	input.ticket_open == true
}

# L1, L3 y L4: denegaciones (prevalecen sobre los permisos).
denegaciones contains "R1" if not rol_ok

denegaciones contains "P4" if input.user.status == "suspendido"

denegaciones contains "P5" if {
	input.action in {"modificar", "eliminar"}
	input.resource.status in {"cerrado", "cerrada"}
}

denegaciones contains "P6" if input.user.org != input.resource.org

denegaciones contains "faltan_atributos" if not completo

denegaciones contains "sin_permiso" if count(permisos) == 0

default allow := false

allow if count(denegaciones) == 0

decision := {
	"allow": allow,
	"reasons": sort(permisos | denegaciones),
}
