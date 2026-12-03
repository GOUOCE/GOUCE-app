import { notificacaoService } from './notificacaoService';

// Token do aparelho registrado nesta sessão; o logout o usa para tirar o aparelho da lista de envio.
let tokenAtual: string | null = null;

export function guardarTokenPush(token: string | null) {
  tokenAtual = token;
}

export function tokenPushAtual() {
  return tokenAtual;
}

const ESPERA_MAXIMA_MS = 2500;

/**
 * Ao sair da conta: o aparelho deixa de receber as notificações dessa conta. Nunca trava nem
 * impede o logout (sem rede ou com a API fora do ar, segue em frente).
 */
export async function removerRegistroPush(): Promise<void> {
  const token = tokenAtual;
  tokenAtual = null;
  if (!token) return;
  try {
    await Promise.race([
      notificacaoService.removerDispositivo(token),
      new Promise<void>((resolve) => setTimeout(resolve, ESPERA_MAXIMA_MS)),
    ]);
  } catch {
    // sem rede ou sessão já inválida: o próximo aluno que registrar o aparelho assume o token
  }
}
