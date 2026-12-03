import { api } from '../api/api';

export interface AvisoItem {
  id: number;
  titulo: string;
  descricao: string;
  autorId: number;
  dataCriacao: string;
  dataAtualizacao: string | null;
}

function mapearAviso(item: any): AvisoItem {
  return {
    id: Number(item.id),
    titulo: String(item.titulo ?? ''),
    descricao: String(item.descricao ?? item.conteudo ?? ''),
    autorId: Number(item.autor_id),
    dataCriacao: String(item.data_criacao ?? ''),
    dataAtualizacao: item.data_atualizacao ? String(item.data_atualizacao) : null,
  };
}

export const avisoService = {
  /** Avisos ativos, do mais recente ao mais antigo. A busca por título é feita na API. */
  async listarAvisos(busca = ''): Promise<AvisoItem[]> {
    const termo = busca.trim();
    const response = await api.get<any[]>('/avisos', {
      params: termo ? { titulo: termo } : undefined,
    });
    return Array.isArray(response.data) ? response.data.map(mapearAviso) : [];
  },

  async publicarAviso(dados: { titulo: string; descricao: string }): Promise<AvisoItem> {
    const response = await api.post<any>('/avisos', dados);
    return mapearAviso(response.data?.data ?? {});
  },

  async editarAviso(
    id: number,
    dados: { titulo?: string; descricao?: string },
  ): Promise<AvisoItem> {
    const response = await api.patch<any>(`/avisos/${id}`, dados);
    return mapearAviso(response.data?.data ?? {});
  },

  /** Inativar é soft delete: o aviso sai do mural, mas continua no banco. */
  async inativarAviso(id: number): Promise<void> {
    await api.delete(`/avisos/${id}`);
  },
};
