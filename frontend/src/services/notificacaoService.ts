import { api } from '../api/api';

export type TipoNotificacao = 'aviso' | 'realocacao';

export interface NotificacaoItem {
  id: number;
  tipo: TipoNotificacao | string;
  titulo: string;
  mensagem: string;
  avisoId: number | null;
  /** Dia da viagem (AAAA-MM-DD), nas notificações de realocação. */
  dataReferencia: string | null;
  dataCriacao: string;
}

export type PlataformaPush = 'android' | 'ios';

function mapearNotificacao(item: any): NotificacaoItem {
  return {
    id: Number(item.id),
    tipo: String(item.tipo ?? ''),
    titulo: String(item.titulo ?? ''),
    mensagem: String(item.mensagem ?? ''),
    avisoId: item.aviso_id == null ? null : Number(item.aviso_id),
    dataReferencia: item.data_referencia ? String(item.data_referencia) : null,
    dataCriacao: String(item.data_criacao ?? ''),
  };
}

export const notificacaoService = {
  /** Eventos do aluno depois de `aposId`, do mais novo ao mais antigo. */
  async listarNovas(aposId?: number | null, limite = 50): Promise<NotificacaoItem[]> {
    const params: Record<string, number> = { limite };
    if (aposId != null) params.apos_id = aposId;
    const response = await api.get<any[]>('/avisos/notificacoes', { params });
    return Array.isArray(response.data) ? response.data.map(mapearNotificacao) : [];
  },

  /** Registra o aparelho para receber as notificações push (HU-024). */
  async registrarDispositivo(token: string, plataforma: PlataformaPush): Promise<void> {
    await api.post('/avisos/notificacoes/dispositivos', { token, plataforma });
  },

  /** Tira o aparelho da lista de envio, ao sair da conta. */
  async removerDispositivo(token: string): Promise<void> {
    await api.delete('/avisos/notificacoes/dispositivos', { data: { token } });
  },
};
