import React from 'react';
import { afterEach, beforeEach, describe, expect, it, jest } from '@jest/globals';
import AsyncStorage from '@react-native-async-storage/async-storage';

import { INTERVALO_CONSULTA_MS, useNotificacoesAluno } from '../useNotificacoesAluno';
import { notificacaoService, type NotificacaoItem } from '../../services/notificacaoService';
import * as push from '../../services/pushNotificacoes';
import * as registro from '../../services/registroPush';

const renderer = jest.requireActual<any>('react-test-renderer');

jest.mock('@react-native-async-storage/async-storage', () => {
  const memoria = new Map<string, string>();
  return {
    __esModule: true,
    default: {
      getItem: jest.fn(async (chave: string) => (memoria.has(chave) ? memoria.get(chave)! : null)),
      setItem: jest.fn(async (chave: string, valor: string) => {
        memoria.set(chave, valor);
      }),
      removeItem: jest.fn(async (chave: string) => {
        memoria.delete(chave);
      }),
      clear: jest.fn(async () => memoria.clear()),
    },
  };
});

jest.mock('../../services/notificacaoService', () => ({
  notificacaoService: {
    listarNovas: jest.fn(),
    registrarDispositivo: jest.fn(),
    removerDispositivo: jest.fn(),
  },
}));

jest.mock('../../services/pushNotificacoes', () => ({
  configurarExibicao: jest.fn(),
  situacaoPermissao: jest.fn(),
  pedirPermissao: jest.fn(),
  obterTokenPush: jest.fn(),
  mostrarAlerta: jest.fn(),
  ouvirToques: jest.fn(),
  toqueQueAbriuOApp: jest.fn(),
}));

jest.mock('../../services/registroPush', () => ({
  guardarTokenPush: jest.fn(),
}));

const mockPush = push as jest.Mocked<typeof push>;
const mockServico = notificacaoService as jest.Mocked<typeof notificacaoService>;
const mockRegistro = registro as jest.Mocked<typeof registro>;

const evento = (id: number, extra: Partial<NotificacaoItem> = {}): NotificacaoItem => ({
  id,
  tipo: 'aviso',
  titulo: `Aviso ${id}`,
  mensagem: `Texto ${id}`,
  avisoId: id,
  dataReferencia: null,
  dataCriacao: new Date().toISOString(),
  ...extra,
});

let abrir: jest.Mock<(destino: any) => void>;
let tocar: (dados: any) => void;
let pararToques: jest.Mock;
let arvore: any;

function Tela({ usuarioId }: { usuarioId: string | undefined }) {
  useNotificacoesAluno({ usuarioId, abrir });
  return null;
}

async function montar(usuarioId: string | null = '7') {
  await renderer.act(async () => {
    arvore = renderer.create(<Tela usuarioId={usuarioId ?? undefined} />);
  });
}

async function passarTempo(ms: number) {
  await renderer.act(async () => {
    await jest.advanceTimersByTimeAsync(ms);
  });
}

describe('useNotificacoesAluno (HU-024)', () => {
  beforeEach(async () => {
    jest.useFakeTimers();
    jest.clearAllMocks();
    await AsyncStorage.clear();
    abrir = jest.fn();
    pararToques = jest.fn();
    mockPush.situacaoPermissao.mockResolvedValue('concedida');
    mockPush.pedirPermissao.mockResolvedValue('concedida');
    mockPush.obterTokenPush.mockResolvedValue(null);
    mockPush.mostrarAlerta.mockResolvedValue(undefined);
    mockPush.toqueQueAbriuOApp.mockResolvedValue(null);
    mockPush.ouvirToques.mockImplementation((aoTocar: any) => {
      tocar = aoTocar;
      return pararToques;
    });
    mockServico.listarNovas.mockResolvedValue([]);
    mockServico.registrarDispositivo.mockResolvedValue(undefined);
  });

  afterEach(async () => {
    await renderer.act(async () => arvore?.unmount());
    arvore = null;
    jest.useRealTimers();
  });

  describe('permissão', () => {
    it('pede a permissão depois do login quando o aluno ainda não a definiu', async () => {
      mockPush.situacaoPermissao.mockResolvedValue('nao_definida');

      await montar();

      expect(mockPush.pedirPermissao).toHaveBeenCalledTimes(1);
      expect(mockServico.listarNovas).toHaveBeenCalled(); // concedida: segue para a consulta
    });

    it('não pergunta de novo quando a permissão já foi concedida', async () => {
      await montar();

      expect(mockPush.pedirPermissao).not.toHaveBeenCalled();
    });

    it('permissão negada: não pede de novo, não registra aparelho e não alerta (FA-002)', async () => {
      mockPush.situacaoPermissao.mockResolvedValue('negada');

      await montar();
      await passarTempo(INTERVALO_CONSULTA_MS * 3);

      expect(mockPush.pedirPermissao).not.toHaveBeenCalled();
      expect(mockPush.obterTokenPush).not.toHaveBeenCalled();
      expect(mockServico.registrarDispositivo).not.toHaveBeenCalled();
      expect(mockServico.listarNovas).not.toHaveBeenCalled();
      expect(mockPush.mostrarAlerta).not.toHaveBeenCalled();
    });

    it('o aluno nega quando o app pergunta: nada é registrado nem consultado', async () => {
      mockPush.situacaoPermissao.mockResolvedValue('nao_definida');
      mockPush.pedirPermissao.mockResolvedValue('negada');

      await montar();

      expect(mockServico.registrarDispositivo).not.toHaveBeenCalled();
      expect(mockServico.listarNovas).not.toHaveBeenCalled();
    });

    it('sem aluno elegível (pendente, reprovado, vínculo vencido, outro perfil) não faz nada', async () => {
      await montar(null);

      expect(mockPush.situacaoPermissao).not.toHaveBeenCalled();
      expect(mockPush.ouvirToques).not.toHaveBeenCalled();
    });
  });

  describe('com push nativo', () => {
    beforeEach(() => {
      mockPush.obterTokenPush.mockResolvedValue({ token: 'ExponentPushToken[abc]', plataforma: 'android' });
    });

    it('registra o aparelho na API e guarda o token para o logout', async () => {
      await montar();

      expect(mockServico.registrarDispositivo).toHaveBeenCalledWith('ExponentPushToken[abc]', 'android');
      expect(mockRegistro.guardarTokenPush).toHaveBeenCalledWith('ExponentPushToken[abc]');
    });

    it('com push ativo não consulta a API (evita alerta em dobro)', async () => {
      await montar();
      await passarTempo(INTERVALO_CONSULTA_MS * 3);

      expect(mockServico.listarNovas).not.toHaveBeenCalled();
      expect(mockPush.mostrarAlerta).not.toHaveBeenCalled();
    });

    it('se a API recusa o registro, a consulta periódica assume', async () => {
      mockServico.registrarDispositivo.mockRejectedValue(new Error('500'));

      await montar();

      expect(mockRegistro.guardarTokenPush).not.toHaveBeenCalled();
      expect(mockServico.listarNovas).toHaveBeenCalled();
    });
  });

  describe('sem push: consulta periódica com alerta local', () => {
    it('a primeira consulta só marca o que já existe, sem alertar sobre o passado', async () => {
      mockServico.listarNovas.mockResolvedValueOnce([evento(9), evento(8)]);

      await montar();

      expect(mockPush.mostrarAlerta).not.toHaveBeenCalled();
      expect(await AsyncStorage.getItem('@GOUOCE:notificacoes-cursor:7')).toBe('9');
    });

    it('alerta cada evento novo, do mais antigo ao mais novo, e avança o cursor', async () => {
      mockServico.listarNovas.mockResolvedValueOnce([evento(9)]);
      await montar();

      mockServico.listarNovas.mockResolvedValueOnce([
        evento(12, { tipo: 'realocacao', avisoId: null, dataReferencia: '2026-11-17', titulo: 'Você foi realocado' }),
        evento(11),
        evento(10),
      ]);
      await passarTempo(INTERVALO_CONSULTA_MS);

      expect(mockServico.listarNovas).toHaveBeenLastCalledWith(9, 50);
      expect(mockPush.mostrarAlerta.mock.calls.map(([alerta]: any) => alerta.titulo)).toEqual([
        'Aviso 10',
        'Aviso 11',
        'Você foi realocado',
      ]);
      expect(mockPush.mostrarAlerta).toHaveBeenLastCalledWith({
        titulo: 'Você foi realocado',
        mensagem: 'Texto 12',
        dados: { tipo: 'realocacao', aviso_id: null, data: '2026-11-17', notificacao_id: 12 },
      });
      expect(await AsyncStorage.getItem('@GOUOCE:notificacoes-cursor:7')).toBe('12');
    });

    it('não repete o alerta de um evento já mostrado', async () => {
      mockServico.listarNovas.mockResolvedValueOnce([evento(9)]);
      await montar();
      mockServico.listarNovas.mockResolvedValueOnce([evento(10)]);
      await passarTempo(INTERVALO_CONSULTA_MS);
      mockServico.listarNovas.mockResolvedValueOnce([]);
      await passarTempo(INTERVALO_CONSULTA_MS);
      await passarTempo(INTERVALO_CONSULTA_MS);

      expect(mockPush.mostrarAlerta).toHaveBeenCalledTimes(1);
    });

    it('lembra o cursor entre aberturas do app: entrega o que chegou enquanto ele estava fechado', async () => {
      await AsyncStorage.setItem('@GOUOCE:notificacoes-cursor:7', '9');
      mockServico.listarNovas.mockResolvedValueOnce([evento(11), evento(10)]);

      await montar();

      expect(mockServico.listarNovas).toHaveBeenCalledWith(9, 50);
      expect(mockPush.mostrarAlerta).toHaveBeenCalledTimes(2);
    });

    it('evento com mais de 24 horas não vira alerta, mas o cursor avança', async () => {
      await AsyncStorage.setItem('@GOUOCE:notificacoes-cursor:7', '9');
      const antigo = new Date(Date.now() - 25 * 3600 * 1000).toISOString();
      mockServico.listarNovas.mockResolvedValueOnce([evento(10, { dataCriacao: antigo })]);

      await montar();

      expect(mockPush.mostrarAlerta).not.toHaveBeenCalled();
      expect(await AsyncStorage.getItem('@GOUOCE:notificacoes-cursor:7')).toBe('10');
    });

    it('cada aluno tem o seu cursor (troca de conta no mesmo aparelho)', async () => {
      await AsyncStorage.setItem('@GOUOCE:notificacoes-cursor:7', '50');
      mockServico.listarNovas.mockResolvedValueOnce([evento(10)]);

      await montar('8');

      expect(mockServico.listarNovas).toHaveBeenCalledWith(null, 50);
      expect(await AsyncStorage.getItem('@GOUOCE:notificacoes-cursor:8')).toBe('10');
      expect(await AsyncStorage.getItem('@GOUOCE:notificacoes-cursor:7')).toBe('50');
    });

    it('falha de rede não derruba a consulta: tenta de novo e entrega depois', async () => {
      mockServico.listarNovas.mockResolvedValueOnce([evento(9)]);
      await montar();
      mockServico.listarNovas.mockRejectedValueOnce(new Error('Network Error'));
      await passarTempo(INTERVALO_CONSULTA_MS);
      expect(mockPush.mostrarAlerta).not.toHaveBeenCalled();

      mockServico.listarNovas.mockResolvedValueOnce([evento(10)]);
      await passarTempo(INTERVALO_CONSULTA_MS);

      expect(mockPush.mostrarAlerta).toHaveBeenCalledTimes(1);
    });

    it('ao sair da tela, para a consulta e os toques', async () => {
      mockServico.listarNovas.mockResolvedValue([]);
      await montar();
      const consultas = mockServico.listarNovas.mock.calls.length;

      await renderer.act(async () => arvore.unmount());
      arvore = null;
      await passarTempo(INTERVALO_CONSULTA_MS * 3);

      expect(mockServico.listarNovas.mock.calls.length).toBe(consultas);
      expect(pararToques).toHaveBeenCalled();
    });
  });

  describe('toque na notificação (AC-03)', () => {
    it('aviso abre o Mural de Avisos', async () => {
      await montar();

      tocar({ tipo: 'aviso', aviso_id: 7, notificacao_id: 3 });

      expect(abrir).toHaveBeenCalledWith({ pathname: '/(aluno)/(tabs)/avisos' });
    });

    it('mudança de ônibus ou de rota abre a Consulta de Alocação do dia', async () => {
      await montar();

      tocar({ tipo: 'realocacao', data: '2026-11-17' });

      expect(abrir).toHaveBeenCalledWith({
        pathname: '/(aluno)/agendamento-detalhes',
        params: { dataIso: '2026-11-17' },
      });
    });

    it('dados desconhecidos não navegam', async () => {
      await montar();

      tocar({ tipo: 'outra-coisa' });
      tocar({});

      expect(abrir).not.toHaveBeenCalled();
    });

    it('aplicativo aberto pela notificação com ele fechado vai direto para a tela', async () => {
      mockPush.toqueQueAbriuOApp.mockResolvedValue({ tipo: 'aviso', aviso_id: 4 });

      await montar();

      expect(abrir).toHaveBeenCalledTimes(1);
      expect(abrir).toHaveBeenCalledWith({ pathname: '/(aluno)/(tabs)/avisos' });
    });

    it('toque depois de sair da tela é ignorado', async () => {
      await montar();
      await renderer.act(async () => arvore.unmount());
      arvore = null;

      tocar({ tipo: 'aviso' });

      expect(abrir).not.toHaveBeenCalled();
    });
  });
});
