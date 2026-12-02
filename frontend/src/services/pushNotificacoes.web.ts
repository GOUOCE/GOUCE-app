import type { PlataformaPush } from './notificacaoService';
import type { DadosNotificacao } from '../utils/notificacoes';

export type SituacaoPermissao = 'concedida' | 'negada' | 'nao_definida';

export interface AlertaLocal {
  titulo: string;
  mensagem: string;
  dados: DadosNotificacao;
}

// No navegador não há push nativo: o alerta usa a notificação do navegador, com o app aberto.
const ouvintes = new Set<(dados: DadosNotificacao) => void>();

function suportado() {
  return typeof window !== 'undefined' && 'Notification' in window;
}

export function configurarExibicao() {}

export async function situacaoPermissao(): Promise<SituacaoPermissao> {
  if (!suportado()) return 'negada';
  if (Notification.permission === 'granted') return 'concedida';
  return Notification.permission === 'denied' ? 'negada' : 'nao_definida';
}

export async function pedirPermissao(): Promise<SituacaoPermissao> {
  if (!suportado()) return 'negada';
  try {
    const resposta = await Notification.requestPermission();
    return resposta === 'granted' ? 'concedida' : 'negada';
  } catch {
    return 'negada';
  }
}

export async function obterTokenPush(): Promise<{ token: string; plataforma: PlataformaPush } | null> {
  return null;
}

export async function mostrarAlerta({ titulo, mensagem, dados }: AlertaLocal): Promise<void> {
  if (!suportado() || Notification.permission !== 'granted') return;
  const notificacao = new Notification(titulo, {
    body: mensagem,
    // Mesma `tag` = o navegador não mostra duas vezes a mesma notificação (várias abas).
    tag: `gouoce-${dados.notificacao_id ?? titulo}`,
    data: dados,
  });
  notificacao.onclick = () => {
    window.focus();
    notificacao.close();
    ouvintes.forEach((ouvinte) => ouvinte(dados));
  };
}

export function ouvirToques(aoTocar: (dados: DadosNotificacao) => void): () => void {
  ouvintes.add(aoTocar);
  return () => {
    ouvintes.delete(aoTocar);
  };
}

export async function toqueQueAbriuOApp(): Promise<DadosNotificacao | null> {
  return null;
}
