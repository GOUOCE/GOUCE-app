import type { NotificacaoItem } from '../services/notificacaoService';

/** Tudo o que o toque numa notificação precisa saber para abrir a tela certa. */
export interface DadosNotificacao {
  tipo?: string;
  aviso_id?: number | string | null;
  data?: string | null;
  notificacao_id?: number | string | null;
}

export interface DestinoNotificacao {
  pathname: string;
  params?: Record<string, string>;
}

const DATA_ISO = /^\d{4}-\d{2}-\d{2}$/;

/**
 * Tela que o toque abre (AC-03): aviso → Mural de Avisos; mudança de rota ou de ônibus →
 * Consulta de Alocação do dia. Sem o dia da viagem, cai na Agenda, onde o aluno escolhe o dia.
 */
export function destinoDaNotificacao(dados: DadosNotificacao | null | undefined): DestinoNotificacao | null {
  if (!dados) return null;
  if (dados.tipo === 'aviso') return { pathname: '/(aluno)/(tabs)/avisos' };
  if (dados.tipo === 'realocacao') {
    if (typeof dados.data === 'string' && DATA_ISO.test(dados.data)) {
      return { pathname: '/(aluno)/agendamento-detalhes', params: { dataIso: dados.data } };
    }
    return { pathname: '/(aluno)/(tabs)/agenda' };
  }
  return null;
}

/** Dados enviados junto com a notificação, no formato do toque. */
export function dadosDoItem(item: NotificacaoItem): DadosNotificacao {
  return {
    tipo: item.tipo,
    aviso_id: item.avisoId,
    data: item.dataReferencia,
    notificacao_id: item.id,
  };
}

export function maiorId(itens: NotificacaoItem[], atual: number | null = null): number | null {
  return itens.reduce<number | null>((maior, item) => (maior === null || item.id > maior ? item.id : maior), atual);
}

/** A API devolve do mais novo ao mais antigo; a notificação sai do mais antigo ao mais novo. */
export function maisAntigoPrimeiro(itens: NotificacaoItem[]): NotificacaoItem[] {
  return [...itens].sort((a, b) => a.id - b.id);
}

/** Notificações mais velhas que isso não viram alerta (o aluno só as vê no mural). */
export const IDADE_MAXIMA_ALERTA_MS = 24 * 60 * 60 * 1000;

export function aindaVale(item: NotificacaoItem, agora: number = Date.now()): boolean {
  const criada = Date.parse(item.dataCriacao);
  return Number.isNaN(criada) || agora - criada <= IDADE_MAXIMA_ALERTA_MS;
}
