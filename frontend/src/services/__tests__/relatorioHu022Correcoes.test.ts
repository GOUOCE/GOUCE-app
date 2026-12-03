import { describe, expect, it, jest } from '@jest/globals';

jest.mock('@/api/api', () => ({ api: { get: jest.fn() } }));
jest.mock('expo-file-system', () => ({ Paths: { cache: 'file://cache/' }, File: class {} }));
jest.mock('expo-sharing', () => ({ shareAsync: jest.fn() }));
jest.mock('@react-native-async-storage/async-storage', () => ({
  getItem: jest.fn(),
  setItem: jest.fn(),
  removeItem: jest.fn(),
  getAllKeys: jest.fn(),
  multiRemove: jest.fn(),
}));

const mockListarFaculdades = jest.fn<() => Promise<any[]>>();
const mockListarBairros = jest.fn<() => Promise<any[]>>();
jest.mock('@/services/faculdadeService', () => ({
  faculdadeService: { listarFaculdades: () => mockListarFaculdades() },
}));
jest.mock('@/services/bairroService', () => ({
  bairroService: { listarBairros: () => mockListarBairros() },
}));

import {
  MENSAGEM_FALHA_LISTAS,
  classificarErroRelatorio,
  converterDataBrParaIso,
  montarQueryRelatorio,
  relatorioService,
} from '../relatorioService';

describe('HU-022 — datas do período (issue #597)', () => {
  it('aceita DD/MM/YYYY e completa dia e mês de um dígito', () => {
    expect(converterDataBrParaIso('23/11/2026')).toEqual({ iso: '2026-11-23' });
    expect(converterDataBrParaIso('1/12/2026')).toEqual({ iso: '2026-12-01' });
    expect(converterDataBrParaIso('29/02/2028')).toEqual({ iso: '2028-02-29' });
  });

  it('recusa data inexistente em vez de rolar para o mês seguinte', () => {
    expect(converterDataBrParaIso('31/02/2026')).toEqual({
      erro: 'Data inexistente. Confira o dia e o mês.',
    });
    expect(converterDataBrParaIso('29/02/2026')).toHaveProperty('erro');
    expect(converterDataBrParaIso('31/04/2026')).toHaveProperty('erro');
    expect(converterDataBrParaIso('00/10/2026')).toHaveProperty('erro');
    expect(converterDataBrParaIso('10/13/2026')).toHaveProperty('erro');
  });

  it('recusa AAAA-MM-DD, ano com 2 dígitos e texto livre com a mensagem de formato', () => {
    const formato = { erro: 'Use o formato DD/MM/YYYY.' };
    expect(converterDataBrParaIso('2026-11-23')).toEqual(formato);
    expect(converterDataBrParaIso('23/11/26')).toEqual(formato);
    expect(converterDataBrParaIso('amanhã')).toEqual(formato);
    expect(converterDataBrParaIso('23-11-2026')).toEqual(formato);
  });
});

describe('HU-022 — erros do relatório (issue #594)', () => {
  it('sem resposta do servidor é falha de conexão', () => {
    expect(classificarErroRelatorio(new Error('Network Error'))).toEqual({
      causa: 'conexao',
      mensagem: 'Sem conexão com o servidor. Verifique sua internet e tente novamente.',
    });
  });

  it('401 é sessão expirada e 403 é falta de permissão', () => {
    expect(classificarErroRelatorio({ response: { status: 401 } }).causa).toBe('sessao');
    expect(classificarErroRelatorio({ response: { status: 403 } }).causa).toBe('permissao');
  });

  it('422 mostra a mensagem do servidor', () => {
    const erro = {
      response: {
        status: 422,
        data: { error: { message: 'A data final não pode ser anterior à data inicial.' } },
      },
    };
    expect(classificarErroRelatorio(erro)).toEqual({
      causa: 'validacao',
      mensagem: 'A data final não pode ser anterior à data inicial.',
    });
  });

  it('outros erros usam texto do que estava sendo feito', () => {
    expect(classificarErroRelatorio({ response: { status: 500 } }, 'gerar').mensagem).toBe(
      'Não foi possível gerar o relatório. Tente novamente.',
    );
    expect(classificarErroRelatorio({ response: { status: 500 } }, 'exportar').mensagem).toBe(
      'Não foi possível exportar o relatório. Tente novamente.',
    );
  });
});

describe('HU-022 — listas de filtros (issues #593 e #594)', () => {
  it('lista só faculdades e bairros ativos, com "Todos"', async () => {
    mockListarFaculdades.mockResolvedValue([
      { id: 1, nome: 'Universidade Federal', sigla: 'UFC', ativo: true },
      { id: 2, nome: 'Antiga', sigla: 'ANT', ativo: false },
    ]);
    mockListarBairros.mockResolvedValue([
      { id: 5, nome: 'Centro', ativo: true },
      { id: 6, nome: 'Inativo', ativo: false },
    ]);
    const opcoes = await relatorioService.obterOpcoesFiltros();
    expect(opcoes.falhaAoCarregarListas).toBe(false);
    expect(opcoes.faculdades.map((o) => o.value)).toEqual(['todas', '1']);
    expect(opcoes.bairros).toEqual([
      { label: 'Todos os bairros', value: 'todos' },
      { label: 'Centro', value: '5' },
    ]);
  });

  it.each([
    ['faculdades', true],
    ['bairros', false],
  ])('avisa quando a lista de %s não carrega', async (qual, faculdadeFalha) => {
    mockListarFaculdades.mockImplementation(() =>
      faculdadeFalha ? Promise.reject(new Error('Network Error')) : Promise.resolve([]),
    );
    mockListarBairros.mockImplementation(() =>
      faculdadeFalha ? Promise.resolve([]) : Promise.reject(new Error('Network Error')),
    );
    const opcoes = await relatorioService.obterOpcoesFiltros();
    expect(qual).toBeTruthy();
    expect(opcoes.falhaAoCarregarListas).toBe(true);
    expect(MENSAGEM_FALHA_LISTAS).toBe('Não foi possível carregar faculdades e bairros. Tente novamente.');
  });

  it('o bairro escolhido vai na consulta como localidadeId e "todos" não filtra', () => {
    const base = { tipo: 'geral', dataInicial: '2026-11-23', dataFinal: '2026-11-27', faculdadeId: 'todas' };
    expect(montarQueryRelatorio({ ...base, bairroId: '5' })).toContain('localidadeId=5');
    expect(montarQueryRelatorio({ ...base, bairroId: 'todos' })).not.toContain('localidadeId');
  });
});
