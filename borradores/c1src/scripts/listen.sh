#!/usr/bin/env bash
# Trae los webhooks de Stripe hasta tu máquina. Deja esta terminal abierta.
# Imprime un whsec_…: cópialo en .env y recrea la api con `docker compose up -d api`.
stripe listen --forward-to localhost:8080/webhooks/stripe \
  --events payment_intent.succeeded,payment_intent.payment_failed,charge.refunded
