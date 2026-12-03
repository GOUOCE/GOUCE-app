import * as Device from 'expo-device';
import * as Notifications from 'expo-notifications';
import { AndroidImportance } from 'expo-notifications';
import Constants from 'expo-constants';
import { isRunningInExpoGo } from 'expo';
import { Platform } from 'react-native';

import type { PlataformaPush } from './notificacaoService';
import type { DadosNotificacao } from '../utils/notificacoes';

export type SituacaoPermissao = 'concedida' | 'negada' | 'nao_definida';

export interface AlertaLocal {
  titulo: string;
  mensagem: string;
  dados: DadosNotificacao;
}

const CANAL_ANDROID = 'avisos';

let exibicaoConfigurada = false;

/** Mostra o alerta mesmo com o aplicativo aberto (por padrão o sistema o esconderia). */
export function configurarExibicao() {
  if (exibicaoConfigurada) return;
  exibicaoConfigurada = true;
  Notifications.setNotificationHandler({
    handleNotification: async () => ({
      shouldShowBanner: true,
      shouldShowList: true,
      shouldPlaySound: true,
      shouldSetBadge: false,
    }),
  });
}

async function prepararCanalAndroid() {
  if (Platform.OS !== 'android') return;
  await Notifications.setNotificationChannelAsync(CANAL_ANDROID, {
    name: 'Avisos e mudanças de rota',
    importance: AndroidImportance.HIGH,
    vibrationPattern: [0, 250, 250, 250],
    lightColor: '#3E5F90',
  });
}

export async function situacaoPermissao(): Promise<SituacaoPermissao> {
  try {
    const { status, canAskAgain } = await Notifications.getPermissionsAsync();
    if (status === 'granted') return 'concedida';
    if (status === 'denied' && !canAskAgain) return 'negada';
    return status === 'denied' ? 'negada' : 'nao_definida';
  } catch {
    // Não conseguir consultar não é permissão concedida: nada é exibido.
    return 'negada';
  }
}

/** Pede a permissão ao aluno; só chamar quando ela ainda não foi definida. */
export async function pedirPermissao(): Promise<SituacaoPermissao> {
  try {
    await prepararCanalAndroid();
    const { status } = await Notifications.requestPermissionsAsync();
    return status === 'granted' ? 'concedida' : 'negada';
  } catch {
    return 'negada';
  }
}

/**
 * Token do serviço de mensageria (Expo Push, que entrega por FCM ou APNs). Devolve `null`
 * quando o aparelho não consegue um (simulador, Expo Go no Android, build sem `projectId`):
 * aí o app usa a consulta periódica à API no lugar do push.
 */
export async function obterTokenPush(): Promise<{ token: string; plataforma: PlataformaPush } | null> {
  if (!Device.isDevice) return null;
  if (isRunningInExpoGo() && Platform.OS === 'android') return null;
  const plataforma: PlataformaPush | null = Platform.OS === 'ios' ? 'ios' : Platform.OS === 'android' ? 'android' : null;
  if (!plataforma) return null;
  const projectId = Constants.expoConfig?.extra?.eas?.projectId ?? Constants.easConfig?.projectId;
  if (!projectId) return null;
  try {
    await prepararCanalAndroid();
    const { data } = await Notifications.getExpoPushTokenAsync({ projectId });
    return data ? { token: data, plataforma } : null;
  } catch {
    return null;
  }
}

/** Alerta local, usado quando não há push (consulta periódica). */
export async function mostrarAlerta({ titulo, mensagem, dados }: AlertaLocal): Promise<void> {
  await Notifications.scheduleNotificationAsync({
    content: { title: titulo, body: mensagem, data: dados as Record<string, unknown>, sound: true },
    trigger: Platform.OS === 'android' ? { channelId: CANAL_ANDROID } : null,
  });
}

/** Chama `aoTocar` quando o aluno toca numa notificação com o aplicativo aberto ou em segundo plano. */
export function ouvirToques(aoTocar: (dados: DadosNotificacao) => void): () => void {
  const assinatura = Notifications.addNotificationResponseReceivedListener((resposta) => {
    aoTocar((resposta.notification.request.content.data ?? {}) as DadosNotificacao);
  });
  return () => assinatura.remove();
}

/** Notificação que abriu o aplicativo estando ele fechado; lida uma vez só. */
export async function toqueQueAbriuOApp(): Promise<DadosNotificacao | null> {
  try {
    const resposta = Notifications.getLastNotificationResponse();
    if (!resposta) return null;
    Notifications.clearLastNotificationResponse();
    return (resposta.notification.request.content.data ?? {}) as DadosNotificacao;
  } catch {
    return null;
  }
}
