import { beforeEach, describe, expect, it, jest } from '@jest/globals';
import { Platform } from 'react-native';

const mockGet = jest.fn<(url: string, config?: unknown) => Promise<any>>();
const mockFileWrite = jest.fn<(...args: unknown[]) => Promise<void>>();
const mockShareAsync = jest.fn<(...args: unknown[]) => Promise<string>>();

jest.mock('@/api/api', () => ({
  api: {
    get: (url: string, config?: unknown) =>
      config === undefined ? mockGet(url) : mockGet(url, config),
  },
}));

jest.mock('expo-file-system', () => ({
  Paths: { cache: 'file://cache/' },
  File: class {
    readonly uri: string;

    constructor(...partes: string[]) {
      this.uri = `file://cache/${partes[partes.length - 1]}`;
    }

    write = (...args: unknown[]) => mockFileWrite(...args);
  },
}));

jest.mock('expo-sharing', () => ({
  shareAsync: (...args: unknown[]) => mockShareAsync(...args),
}));

jest.mock('@react-native-async-storage/async-storage', () => ({
  getItem: jest.fn(),
  setItem: jest.fn(),
  removeItem: jest.fn(),
  getAllKeys: jest.fn(),
  multiRemove: jest.fn(),
}));

import {
  RelatorioTransporteDTO,
  normalizarTipoRelatorio,
  relatorioService,
} from '../relatorioService';

Object.defineProperty(Platform, 'OS', { value: 'ios', configurable: true });

const relatorioVazio: RelatorioTransporteDTO = {
  filtros: {
    tipo: 'agendamentos_embarques',
    data_inicio: '2026-11-01',
    data_fim: '2026-11-05',
    faculdade_id: null,
    bairro_id: null,
    faculdade_nome: null,
    bairro_nome: null,
  },
  mensagem: 'Nenhum dado encontrado para os filtros informados.',
  emitido_por: 'Administrador',
  emitido_em: '2026-11-26',
  total_agendamentos: 0,
  total_embarques: 0,
  total_faltas: 0,
  total_pendentes: 0,
  taxa_comparecimento: 0,
  taxa_faltas: 0,
  rota_maior_demanda: 'Sem rota',
  linhas: [],
  motoristas: [],
  por_faculdade: [],
  por_bairro: [],
};

const relatorioAgendamentos: RelatorioTransporteDTO = {
  ...relatorioVazio,
  filtros: {
    ...relatorioVazio.filtros,
    data_inicio: '2026-11-16',
    data_fim: '2026-11-20',
    faculdade_id: 1,
    bairro_id: 2,
    faculdade_nome: 'UFC',
    bairro_nome: 'Centro',
  },
  mensagem: null,
  total_agendamentos: 10,
  total_embarques: 8,
  total_faltas: 1,
  total_pendentes: 1,
  taxa_comparecimento: 80,
  taxa_faltas: 10,
  rota_maior_demanda: 'Rota Centro - UFC',
  linhas: [
    {
      data: '2026-11-17',
      rota: 'Rota Centro - UFC',
      localidades: ['Centro'],
      faculdades_destino: ['UFC'],
      agendados: 10,
      embarques: 8,
      faltas: 1,
      pendentes: 1,
      taxa_presenca: 80,
    },
  ],
  por_faculdade: [
    { nome: 'UFC', agendamentos: 10, embarques: 8, faltas: 1, pendentes: 1 },
  ],
  por_bairro: [
    { nome: 'Centro', agendamentos: 10, embarques: 8, faltas: 1, pendentes: 1 },
  ],
};

describe('HU-022 - integração com a API real de relatórios', () => {
  beforeEach(() => {
    mockGet.mockReset();
    mockFileWrite.mockReset();
    mockShareAsync.mockReset();
    mockFileWrite.mockResolvedValue(undefined);
    mockShareAsync.mockResolvedValue('arquivo compartilhado');
  });

  it('normaliza os tipos do BDD para os valores aceitos pela API', () => {
    expect(normalizarTipoRelatorio('Agendamentos e embarques')).toBe('agendamentos_embarques');
    expect(normalizarTipoRelatorio('Motoristas')).toBe('motoristas');
  });

  it('AC-01/02/09 consulta o backend com filtros camelCase e preserva totais e taxa', async () => {
    mockGet.mockResolvedValueOnce({ data: relatorioAgendamentos });

    const resultado = await relatorioService.gerarRelatorio({
      tipo: 'agendamentos_embarques',
      dataInicial: '2026-11-16',
      dataFinal: '2026-11-20',
      faculdadeId: '1',
      bairroId: '2',
    });

    expect(mockGet).toHaveBeenCalledWith(
      '/relatorios/transporte-universitario?tipo=agendamentos_embarques&dataInicio=2026-11-16&dataFim=2026-11-20&faculdadeId=1&localidadeId=2',
    );
    expect(resultado.total_agendamentos).toBe(10);
    expect(resultado.total_embarques).toBe(8);
    expect(resultado.taxa_comparecimento).toBe(80);
    expect(resultado.linhas[0]).toMatchObject({
      rota: 'Rota Centro - UFC',
      localidades: ['Centro'],
      faculdades_destino: ['UFC'],
    });
  });

  it('AC-07/08 preserva dias trabalhados e escala devolvidos pelo backend', async () => {
    const relatorioMotoristas: RelatorioTransporteDTO = {
      ...relatorioVazio,
      filtros: { ...relatorioVazio.filtros, tipo: 'motoristas' },
      mensagem: null,
      motoristas: [
        {
          nome: 'Carlos Silva',
          dias_trabalhados: 3,
          rotas_alocadas: 'Rota Centro - UFC, Rota Campo Velho - UFC',
          escala: 'Seg, Ter e Sáb (Rota Centro - UFC) • Sex (Rota Campo Velho - UFC)',
        },
      ],
    };
    mockGet.mockResolvedValueOnce({ data: relatorioMotoristas });

    const resultado = await relatorioService.gerarRelatorio({
      tipo: 'motoristas',
      dataInicial: '2026-11-16',
      dataFinal: '2026-11-20',
    });

    expect(resultado.motoristas[0].dias_trabalhados).toBe(3);
    expect(resultado.motoristas[0].escala).toContain('Rota Centro - UFC');
    expect(mockGet).toHaveBeenCalledWith(
      '/relatorios/transporte-universitario?tipo=motoristas&dataInicio=2026-11-16&dataFim=2026-11-20',
    );
  });

  it('FA-001 mantém a mensagem e os totais zerados devolvidos pela API', async () => {
    mockGet.mockResolvedValueOnce({ data: relatorioVazio });

    const resultado = await relatorioService.gerarRelatorio({
      tipo: 'agendamentos_embarques',
      dataInicial: '2026-11-01',
      dataFinal: '2026-11-05',
    });

    expect(resultado.mensagem).toBe('Nenhum dado encontrado para os filtros informados.');
    expect(resultado.total_agendamentos).toBe(0);
    expect(resultado.linhas).toEqual([]);
  });

  it('FA-002 propaga o erro 422 da API em vez de usar fallback', async () => {
    const erro = new Error('Período inválido');
    mockGet.mockRejectedValueOnce(erro);

    await expect(
      relatorioService.gerarRelatorio({
        tipo: 'geral',
        dataInicial: '2026-11-20',
        dataFinal: '2026-11-16',
      }),
    ).rejects.toBe(erro);
  });

  it('AC-03 exporta PDF pela API e salva o arquivo no dispositivo', async () => {
    mockGet.mockResolvedValueOnce({
      data: new Uint8Array([1, 2, 3]).buffer,
      headers: { 'content-disposition': 'attachment; filename="relatorio.pdf"' },
    });

    const nome = await relatorioService.exportarRelatorio('pdf', {
      tipo: 'agendamentos_embarques',
      dataInicial: '2026-11-16',
      dataFinal: '2026-11-20',
      faculdadeId: 1,
    });

    expect(mockGet).toHaveBeenCalledWith(
      '/relatorios/transporte-universitario/exportacao?tipo=agendamentos_embarques&dataInicio=2026-11-16&dataFim=2026-11-20&faculdadeId=1&formato=pdf',
      { responseType: 'arraybuffer' },
    );
    expect(nome).toBe('relatorio.pdf');
    expect(mockFileWrite).toHaveBeenCalled();
    expect(mockShareAsync).toHaveBeenCalledWith(
      'file://cache/relatorio.pdf',
      expect.objectContaining({ mimeType: 'application/pdf' }),
    );
  });

  it('AC-03 exporta planilha XLSX com o MIME e a extensão corretos', async () => {
    mockGet.mockResolvedValueOnce({
      data: new Uint8Array([4, 5]).buffer,
      headers: {},
    });

    const nome = await relatorioService.exportarRelatorio('planilha', {
      tipo: 'motoristas',
      dataInicial: '2026-11-16',
      dataFinal: '2026-11-20',
      bairroId: 2,
    });

    expect(mockGet).toHaveBeenCalledWith(
      '/relatorios/transporte-universitario/exportacao?tipo=motoristas&dataInicio=2026-11-16&dataFim=2026-11-20&localidadeId=2&formato=planilha',
      { responseType: 'arraybuffer' },
    );
    expect(nome).toBe('relatorio-transporte-universitario_2026-11-16_2026-11-20.xlsx');
    expect(mockShareAsync).toHaveBeenCalledWith(
      'file://cache/relatorio-transporte-universitario_2026-11-16_2026-11-20.xlsx',
      expect.objectContaining({
        mimeType: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
      }),
    );
  });
});
