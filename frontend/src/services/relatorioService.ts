import { api } from '@/api/api';
import { getErrorMessage } from '@/utils/errorUtils';
import { bairroService } from '@/services/bairroService';
import { faculdadeService } from '@/services/faculdadeService';
import { File, Paths } from 'expo-file-system';
import * as Sharing from 'expo-sharing';
import { Platform } from 'react-native';

export type TipoRelatorio = 'geral' | 'agendamentos_embarques' | 'motoristas';
export type FormatoExportacao = 'pdf' | 'planilha';

export interface OpcaoSelect {
  label: string;
  value: string;
}

export interface OpcoesFiltro {
  tiposRelatorio: OpcaoSelect[];
  faculdades: OpcaoSelect[];
  bairros: OpcaoSelect[];
  /** true quando faculdades ou bairros não puderam ser carregados. */
  falhaAoCarregarListas: boolean;
}

export type CausaErroRelatorio = 'conexao' | 'sessao' | 'permissao' | 'validacao' | 'generico';

export interface ErroRelatorio {
  causa: CausaErroRelatorio;
  mensagem: string;
}

export interface FiltrosForm {
  tipo: TipoRelatorio;
  dataInicial: string;
  dataFinal: string;
  faculdadeId: string;
  bairroId: string;
}

export interface ErrosForm {
  tipo?: string;
  dataInicial?: string;
  dataFinal?: string;
  faculdadeId?: string;
  bairroId?: string;
  geral?: string;
}

export interface FiltrosRelatorioPayload {
  tipo: TipoRelatorio | string;
  dataInicial: string;
  dataFinal: string;
  faculdadeId?: string | number | null;
  bairroId?: string | number | null;
}

export interface FiltrosRelatorioDTO {
  tipo: TipoRelatorio;
  data_inicio: string;
  data_fim: string;
  faculdade_id: number | null;
  bairro_id: number | null;
  faculdade_nome: string | null;
  bairro_nome: string | null;
}

export interface LinhaRelatorioDTO {
  data: string;
  rota: string;
  localidades: string[];
  faculdades_destino: string[];
  agendados: number;
  embarques: number;
  faltas: number;
  pendentes: number;
  taxa_presenca: number;
}

export interface MotoristaRelatorioDTO {
  nome: string;
  dias_trabalhados: number;
  rotas_alocadas: string;
  escala: string;
}

export interface TotalCategoriaRelatorioDTO {
  nome: string;
  agendamentos: number;
  embarques: number;
  faltas: number;
  pendentes: number;
}

export interface RelatorioTransporteDTO {
  filtros: FiltrosRelatorioDTO;
  mensagem: string | null;
  emitido_por: string;
  emitido_em: string;
  total_agendamentos: number;
  total_embarques: number;
  total_faltas: number;
  total_pendentes: number;
  taxa_comparecimento: number;
  taxa_faltas: number;
  rota_maior_demanda: string;
  linhas: LinhaRelatorioDTO[];
  motoristas: MotoristaRelatorioDTO[];
  por_faculdade: TotalCategoriaRelatorioDTO[];
  por_bairro: TotalCategoriaRelatorioDTO[];
}

const TIPOS_RELATORIO: Record<TipoRelatorio, string> = {
  geral: 'Geral',
  agendamentos_embarques: 'Agendamentos e embarques',
  motoristas: 'Motoristas',
};

const MIME_EXPORTACAO: Record<FormatoExportacao, string> = {
  pdf: 'application/pdf',
  planilha: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
};

const EXTENSAO_EXPORTACAO: Record<FormatoExportacao, string> = {
  pdf: 'pdf',
  planilha: 'xlsx',
};

export function normalizarTipoRelatorio(tipo: string): TipoRelatorio {
  const normalizados: Record<string, TipoRelatorio> = {
    agendamentos: 'agendamentos_embarques',
    agendamentos_embarques: 'agendamentos_embarques',
    'agendamentos e embarques': 'agendamentos_embarques',
    motoristas: 'motoristas',
    geral: 'geral',
  };
  return normalizados[tipo.trim().toLowerCase()] ?? 'geral';
}

export function labelTipoRelatorio(tipo: string): string {
  return TIPOS_RELATORIO[normalizarTipoRelatorio(tipo)];
}

export function formatarPercentualRelatorio(valor: number): string {
  return `${valor.toFixed(1).replace('.', ',')}%`;
}

export const MENSAGEM_FALHA_LISTAS = 'Não foi possível carregar faculdades e bairros. Tente novamente.';

export type ResultadoData = { iso: string } | { erro: string };

/**
 * Converte DD/MM/YYYY (dia e mês podem ter 1 ou 2 dígitos) em AAAA-MM-DD.
 * Recusa outros formatos (inclusive AAAA-MM-DD) e datas que não existem no calendário (ex.: 31/02/2026).
 */
export function converterDataBrParaIso(texto: string): ResultadoData {
  const correspondencia = texto.trim().match(/^(\d{1,2})\/(\d{1,2})\/(\d{4})$/);
  if (!correspondencia) return { erro: 'Use o formato DD/MM/YYYY.' };
  const dia = Number(correspondencia[1]);
  const mes = Number(correspondencia[2]);
  const ano = Number(correspondencia[3]);
  const data = new Date(ano, mes - 1, dia);
  const existe =
    ano >= 1900 &&
    data.getFullYear() === ano &&
    data.getMonth() === mes - 1 &&
    data.getDate() === dia;
  if (!existe) return { erro: 'Data inexistente. Confira o dia e o mês.' };
  return { iso: `${ano}-${String(mes).padStart(2, '0')}-${String(dia).padStart(2, '0')}` };
}

/** Diferencia conexão, sessão, permissão e validação do servidor para a mensagem exibida. */
export function classificarErroRelatorio(erro: any, acao: 'gerar' | 'exportar' = 'gerar'): ErroRelatorio {
  const verbo = acao === 'gerar' ? 'gerar o relatório' : 'exportar o relatório';
  const status = erro?.response?.status;
  if (!erro?.response) {
    return {
      causa: 'conexao',
      mensagem: 'Sem conexão com o servidor. Verifique sua internet e tente novamente.',
    };
  }
  if (status === 401) {
    return { causa: 'sessao', mensagem: 'Sua sessão expirou. Entre novamente para continuar.' };
  }
  if (status === 403) {
    return { causa: 'permissao', mensagem: 'Você não tem permissão para gerar relatórios.' };
  }
  if (status === 400 || status === 422) {
    return {
      causa: 'validacao',
      mensagem: getErrorMessage(erro, 'Os filtros informados não são válidos. Revise o período e tente novamente.'),
    };
  }
  return { causa: 'generico', mensagem: `Não foi possível ${verbo}. Tente novamente.` };
}

export function formatarDataRelatorio(dataIso: string): string {
  const [ano, mes, dia] = dataIso.split('-');
  return dia && mes && ano ? `${dia}/${mes}/${ano}` : dataIso;
}

function idValido(valor: string | number | null | undefined): string | undefined {
  if (valor === null || valor === undefined || valor === '') return undefined;
  const id = Number(valor);
  return Number.isInteger(id) && id > 0 ? String(id) : undefined;
}

export function montarQueryRelatorio(payload: FiltrosRelatorioPayload): string {
  const parametros = new URLSearchParams({
    tipo: normalizarTipoRelatorio(payload.tipo),
    dataInicio: payload.dataInicial,
    dataFim: payload.dataFinal,
  });
  const faculdadeId = idValido(payload.faculdadeId);
  const localidadeId = idValido(payload.bairroId);
  if (faculdadeId) parametros.set('faculdadeId', faculdadeId);
  if (localidadeId) parametros.set('localidadeId', localidadeId);
  return parametros.toString();
}

function nomeArquivoExportado(
  cabecalho: string | string[] | undefined,
  payload: FiltrosRelatorioPayload,
  formato: FormatoExportacao,
): string {
  const valor = Array.isArray(cabecalho) ? cabecalho[0] : cabecalho;
  const correspondencia = valor?.match(/filename="?([^";]+)"?/i);
  return (
    correspondencia?.[1] ||
    `relatorio-transporte-universitario_${payload.dataInicial}_${payload.dataFinal}.${EXTENSAO_EXPORTACAO[formato]}`
  );
}

async function salvarArquivo(conteudo: ArrayBuffer, nome: string, mimeType: string): Promise<void> {
  if (Platform.OS === 'web') {
    const url = URL.createObjectURL(new Blob([conteudo], { type: mimeType }));
    const link = document.createElement('a');
    link.href = url;
    link.download = nome;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
    return;
  }

  const arquivo = new File(Paths.cache, nome);
  await arquivo.write(new Uint8Array(conteudo));
  await Sharing.shareAsync(arquivo.uri, { mimeType, dialogTitle: nome });
}

export const relatorioService = {
  async obterOpcoesFiltros(): Promise<OpcoesFiltro> {
    const tiposRelatorio = (Object.keys(TIPOS_RELATORIO) as TipoRelatorio[]).map((valor) => ({
      label: TIPOS_RELATORIO[valor],
      value: valor,
    }));

    const [faculdadesResultado, bairrosResultado] = await Promise.allSettled([
      faculdadeService.listarFaculdades(),
      bairroService.listarBairros(),
    ]);

    const faculdades =
      faculdadesResultado.status === 'fulfilled'
        ? faculdadesResultado.value
            .filter((faculdade) => faculdade.ativo)
            .map((faculdade) => ({
              label: faculdade.sigla
                ? `${faculdade.sigla} - ${faculdade.nome}`
                : faculdade.nome,
              value: String(faculdade.id),
            }))
        : [];

    const bairros =
      bairrosResultado.status === 'fulfilled'
        ? bairrosResultado.value
            .filter((bairro) => bairro.ativo)
            .map((bairro) => ({
              label: bairro.nome,
              value: String(bairro.id),
            }))
        : [];

    return {
      tiposRelatorio,
      faculdades: [{ label: 'Todas as faculdades', value: 'todas' }, ...faculdades],
      bairros: [{ label: 'Todos os bairros', value: 'todos' }, ...bairros],
      falhaAoCarregarListas:
        faculdadesResultado.status === 'rejected' || bairrosResultado.status === 'rejected',
    };
  },

  async gerarRelatorio(payload: FiltrosRelatorioPayload): Promise<RelatorioTransporteDTO> {
    const response = await api.get<RelatorioTransporteDTO>(
      `/relatorios/transporte-universitario?${montarQueryRelatorio(payload)}`,
    );
    return response.data;
  },

  async exportarRelatorio(
    formato: FormatoExportacao,
    payload: FiltrosRelatorioPayload,
  ): Promise<string> {
    const query = `${montarQueryRelatorio(payload)}&formato=${formato}`;
    const response = await api.get<ArrayBuffer>(
      `/relatorios/transporte-universitario/exportacao?${query}`,
      { responseType: 'arraybuffer' },
    );
    const nome = nomeArquivoExportado(
      response.headers?.['content-disposition'] as string | string[] | undefined,
      payload,
      formato,
    );
    await salvarArquivo(response.data, nome, MIME_EXPORTACAO[formato]);
    return nome;
  },
};
