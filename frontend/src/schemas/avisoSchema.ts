import { z } from 'zod';

// Limites e mensagens iguais às do backend (CriarAvisoDTO / AtualizarAvisoDTO).
export const TITULO_MIN = 3;
export const TITULO_MAX = 150;
export const DESCRICAO_MIN = 3;
export const DESCRICAO_MAX = 2000;

const tituloSchema = z
  .string({ required_error: 'Título é obrigatório.' })
  .transform((valor) => valor.trim().replace(/\s+/g, ' '))
  .pipe(
    z
      .string()
      .min(1, 'Título é obrigatório.')
      .min(TITULO_MIN, `O título deve ter pelo menos ${TITULO_MIN} caracteres.`)
      .max(TITULO_MAX, `O título deve ter no máximo ${TITULO_MAX} caracteres.`),
  );

const descricaoSchema = z
  .string({ required_error: 'Descrição é obrigatória.' })
  .transform((valor) => valor.trim())
  .pipe(
    z
      .string()
      .min(1, 'Descrição é obrigatória.')
      .min(DESCRICAO_MIN, `A descrição deve ter pelo menos ${DESCRICAO_MIN} caracteres.`)
      .max(DESCRICAO_MAX, `A descrição deve ter no máximo ${DESCRICAO_MAX} caracteres.`),
  );

export const avisoSchema = z.object({
  titulo: tituloSchema,
  descricao: descricaoSchema,
});

export type AvisoFormInput = z.input<typeof avisoSchema>;
export type AvisoFormData = z.output<typeof avisoSchema>;
