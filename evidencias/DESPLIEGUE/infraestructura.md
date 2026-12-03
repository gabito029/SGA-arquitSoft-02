# Infraestructura de producción (incremento 004, T008–T014)

Creada el 2026-11-30 con el AWS MCP (perfil `sga`). Los identificadores no son secretos.

| Elemento | Valor |
|---|---|
| Cuenta / plan | Plan FREE, 100 USD de créditos (vencen el 2027-05-30) |
| Región | us-east-2 (zona us-east-2a) |
| Par de claves | `sga-admin` (`key-07b72291e09cd1b08`, ed25519). Generado en el equipo de la autora; solo se importó la clave pública |
| Grupo de seguridad | `sga-produccion` (`sg-0d89f13ae5b3a8242`, VPC por defecto `vpc-011dc245bd3b44111`): 22/tcp desde cualquier origen (solo clave); 80 y 443/tcp solo desde los 15 rangos IPv4 y 7 IPv6 de Cloudflare publicados el 2026-11-30 |
| Instancia | `i-0e28916ca851a6efc`, `c7i-flex.large` (2 vCPU, 4 GB), AMI `ami-0b01ed713590ef077` (Ubuntu 24.04 LTS amd64, parámetro SSM de Canonical), 30 GB gp3 cifrado, IMDSv2 obligatorio, protección contra terminación, `Name=sga-produccion` |
| IP elástica | **18.225.158.32** (`eipalloc-0698ddbd928ee0582`) |
| Presupuesto | `sga-mensual`: 40 USD/mes, gasto real sin descontar créditos, avisos por correo al 50 %, 80 % y 100 % |

## Por qué c7i-flex.large y no t3.medium

`RunInstances` con `t3.medium` respondió `InvalidParameterCombination: The specified instance type
is not eligible for Free Tier`. La autora eligió `c7i-flex.large`, que tiene los mismos 4 GB y es
apta para el plan FREE (research §2).

## Cierre

**Decisión de la autora (T040, 2026-12-02):** la instancia se mantiene encendida hasta la evaluación
final (≈ 68 USD/mes, con cargo a los créditos).

Tras la evaluación final, la instancia se detendrá o se eliminará. Para eliminarla, primero hay que
quitar la protección contra terminación y después liberar la IP elástica.
