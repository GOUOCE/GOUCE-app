import { describe, expect, it, jest, beforeEach } from '@jest/globals';

import { api } from '../../api/api';
import { notificacaoService } from '../notificacaoService';
import { guardarTokenPush, removerRegistroPush, tokenPushAtual } from '../registroPush';

jest.mock('../../api/api', () => ({
  api: { get: jest.fn(), post: jest.fn(), delete: jest.fn() },
}));

const mockApi = api as jest.Mocked<typeof api>;

describe('notificacaoService (HU-024)', () => {
  beforeEach(() => {
    jest.clearAllMocks();
    guardarTokenPush(null);
  });

  it('lista as notificações novas com o cursor e converte os campos', async () => {
    mockApi.get.mockResolvedValue({
      data: [
        {
          id: 12,
          tipo: 'realocacao',
          app_nome: 'GOUOCE',
          titulo: 'Você foi realocado',
          mensagem: 'Sua viagem de 17/11/2026 foi alterada.',
          aviso_id: null,
          data_referencia: '2026-11-17',
          data_criacao: '2026-11-16T20:00:00Z',
        },
      ],
    });

    const lista = await notificacaoService.listarNovas(10, 50);

    expect(mockApi.get).toHaveBeenCalledWith('/avisos/notificacoes', { params: { limite: 50, apos_id: 10 } });
    expect(lista).toEqual([
      {
        id: 12,
        tipo: 'realocacao',
        titulo: 'Você foi realocado',
        mensagem: 'Sua viagem de 17/11/2026 foi alterada.',
        avisoId: null,
        dataReferencia: '2026-11-17',
        dataCriacao: '2026-11-16T20:00:00Z',
      },
    ]);
  });

  it('sem cursor não manda apos_id', async () => {
    mockApi.get.mockResolvedValue({ data: [] });

    await notificacaoService.listarNovas(null);

    expect(mockApi.get).toHaveBeenCalledWith('/avisos/notificacoes', { params: { limite: 50 } });
  });

  it('registra e remove o aparelho', async () => {
    mockApi.post.mockResolvedValue({ data: {} });
    mockApi.delete.mockResolvedValue({ data: {} });

    await notificacaoService.registrarDispositivo('ExponentPushToken[abc]', 'android');
    await notificacaoService.removerDispositivo('ExponentPushToken[abc]');

    expect(mockApi.post).toHaveBeenCalledWith('/avisos/notificacoes/dispositivos', {
      token: 'ExponentPushToken[abc]',
      plataforma: 'android',
    });
    expect(mockApi.delete).toHaveBeenCalledWith('/avisos/notificacoes/dispositivos', {
      data: { token: 'ExponentPushToken[abc]' },
    });
  });
});

describe('registroPush (logout)', () => {
  beforeEach(() => {
    jest.clearAllMocks();
    guardarTokenPush(null);
  });

  it('ao sair, tira o aparelho da lista e esquece o token', async () => {
    mockApi.delete.mockResolvedValue({ data: {} });
    guardarTokenPush('ExponentPushToken[abc]');

    await removerRegistroPush();

    expect(mockApi.delete).toHaveBeenCalledTimes(1);
    expect(tokenPushAtual()).toBeNull();
  });

  it('sem aparelho registrado não chama a API', async () => {
    await removerRegistroPush();

    expect(mockApi.delete).not.toHaveBeenCalled();
  });

  it('sem rede, o logout segue em frente', async () => {
    mockApi.delete.mockRejectedValue(new Error('Network Error'));
    guardarTokenPush('ExponentPushToken[abc]');

    await expect(removerRegistroPush()).resolves.toBeUndefined();
    expect(tokenPushAtual()).toBeNull();
  });

  it('API que não responde não prende o logout', async () => {
    jest.useFakeTimers();
    mockApi.delete.mockReturnValue(new Promise(() => {}) as any);
    guardarTokenPush('ExponentPushToken[abc]');

    const saida = removerRegistroPush();
    await jest.advanceTimersByTimeAsync(3000);

    await expect(saida).resolves.toBeUndefined();
    jest.useRealTimers();
  });
});
