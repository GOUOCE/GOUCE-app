import React, { useState, useEffect } from 'react';
import { StyleSheet, View, ScrollView, TouchableOpacity, Modal } from 'react-native';
import { Text, Button, Surface } from 'react-native-paper';
import { useRouter } from 'expo-router';
import { ChevronLeft, ChevronDown, Bus, RefreshCcw, RefreshCw } from 'lucide-react-native';

import {
  rodizioService,
  ContextoRodizio,
  PreviaRodizio,
  RodizioPayload,
} from '@/services/rodizioService';
import { AppPopup, PopupType } from '@/components/ui/AppPopup';

interface OpcaoSelect {
  label: string;
  value: string;
}

function dataLocalIso(data: Date): string {
  const ano = data.getFullYear();
  const mes = String(data.getMonth() + 1).padStart(2, '0');
  const dia = String(data.getDate()).padStart(2, '0');
  return `${ano}-${mes}-${dia}`;
}

function proximaSegunda(): string {
  const hoje = new Date();
  const diasAteSegunda = (8 - hoje.getDay()) % 7 || 7;
  const proxima = new Date(hoje.getFullYear(), hoje.getMonth(), hoje.getDate() + diasAteSegunda);
  return dataLocalIso(proxima);
}

function formatarData(dataIso: string): string {
  return new Date(`${dataIso}T12:00:00`).toLocaleDateString('pt-BR');
}

function montarPayload(contexto: ContextoRodizio, rotaInicialId: string): RodizioPayload | null {
  const total = Math.min(contexto.rotas.length, contexto.onibus.length);
  if (total === 0) {
    return null;
  }
  const indiceInicial = Math.max(
    0,
    contexto.rotas.findIndex((rota) => String(rota.id) === rotaInicialId)
  );
  const itens: RodizioPayload['itens'] = [];
  for (let indice = 0; indice < total; indice += 1) {
    const rota = contexto.rotas[(indiceInicial + indice) % contexto.rotas.length];
    const onibus = contexto.onibus[indice];
    for (const turno of ['ida', 'volta'] as const) {
      itens.push({ rota_id: rota.id, onibus_id: onibus.placa, turno });
    }
  }
  return {
    data_inicio: contexto.configuracao?.data_inicio ?? proximaSegunda(),
    semanas: contexto.configuracao?.semanas ?? 4,
    itens,
  };
}

export default function ConfigurarRodizioScreen() {
  const router = useRouter();

  const [contexto, setContexto] = useState<ContextoRodizio | null>(null);
  const [proximaRotaId, setProximaRotaId] = useState<string>('');
  const [opcoesRotas, setOpcoesRotas] = useState<OpcaoSelect[]>([]);
  const [previa, setPrevia] = useState<PreviaRodizio | null>(null);
  const [isLoading, setIsLoading] = useState(false);

  // Modal Dropdown
  const [modalPickerVisible, setModalPickerVisible] = useState(false);

  // AppPopup de Confirmação
  const [modalConfirmarVisible, setModalConfirmarVisible] = useState(false);

  // AppPopup de Resultado (Sucesso/Erro)
  const [popupResultado, setPopupResultado] = useState<{
    visible: boolean;
    type?: PopupType;
    title: string;
    message: string;
  }>({
    visible: false,
    title: '',
    message: '',
  });

  useEffect(() => {
    let ativo = true;
    async function carregar() {
      try {
        const dados = await rodizioService.obterContexto();
        if (!ativo) {
          return;
        }
        setContexto(dados);
        const rotas = dados.rotas.map((r) => ({ label: r.nome, value: String(r.id) }));
        setOpcoesRotas(rotas);

        const rotaId = rotas.some((r) => r.value === proximaRotaId)
          ? proximaRotaId
          : rotas[0]?.value ?? '';
        setProximaRotaId(rotaId);

        const payloadPreview = montarPayload(dados, rotaId);
        if (!payloadPreview) {
          setPrevia(null);
          return;
        }

        const prev = await rodizioService.gerarPrevia(payloadPreview);
        if (ativo) {
          setPrevia(prev);
        }
      } catch {
        if (ativo) {
          setContexto(null);
          setPrevia(null);
        }
      }
    }
    carregar();
    return () => {
      ativo = false;
    };
  }, [proximaRotaId]);

  const getLabelRota = (val: string) => {
    const achado = opcoesRotas.find((r) => r.value === val);
    return achado ? achado.label : 'Selecione a rota';
  };

  const handleIniciarSalvar = () => {
    setModalConfirmarVisible(true);
  };

  const handleConfirmarSalvar = async () => {
    setModalConfirmarVisible(false);
    setIsLoading(true);

    try {
      const payloadConfirmar = contexto ? montarPayload(contexto, proximaRotaId) : null;
      if (!payloadConfirmar) {
        setPopupResultado({
          visible: true,
          type: 'error',
          title: 'Erro no Rodízio',
          message: 'Cadastre ao menos uma rota e um ônibus ativos para configurar o rodízio.',
        });
        return;
      }

      const res = await rodizioService.confirmar(payloadConfirmar);

      setPopupResultado({
        visible: true,
        type: 'success',
        title: 'Rodízio Confirmado',
        message: res.mensagem || 'Rodízio de frota confirmado com sucesso.',
      });
    } catch (err: any) {
      const msgErro =
        err?.response?.data?.error?.message ||
        err?.message ||
        'Não foi possível salvar o padrão de rodízio. Tente novamente.';
      setPopupResultado({
        visible: true,
        type: 'error',
        title: 'Erro no Rodízio',
        message: msgErro,
      });
    } finally {
      setIsLoading(false);
    }
  };

  const dataInicioCiclo =
    previa?.data_inicio ?? contexto?.configuracao?.data_inicio ?? proximaSegunda();
  const veiculosNoCiclo =
    previa?.escalas?.[0]?.itens
      ? new Set(previa.escalas[0].itens.map((item) => item.onibus_id)).size
      : Math.min(contexto?.rotas.length ?? 0, contexto?.onibus.length ?? 0);
  const totalAlertas = previa?.alertas?.length ?? 0;
  const onibusInicial = contexto?.onibus[0];

  return (
    <View style={[styles.container, { backgroundColor: '#F8F9FF' }]}>
      {/* Header */}
      <View style={styles.header}>
        <TouchableOpacity onPress={() => router.back()}>
          <ChevronLeft size={32} color="#333" />
        </TouchableOpacity>
        <Text variant="headlineSmall" style={styles.headerTitle}>Configurar Rodízio</Text>
      </View>

      {/* Pop-up de Confirmação */}
      <AppPopup
        visible={modalConfirmarVisible}
        type="warning"
        title="Confirmar rodízio de frota?"
        message={`As novas rotas serão aplicadas a toda a frota a partir de ${formatarData(dataInicioCiclo)}. Esta ação atualizará as alocações diárias automáticas.`}
        confirmText="Confirmar"
        cancelText="Cancelar"
        onConfirm={handleConfirmarSalvar}
        onDismiss={() => setModalConfirmarVisible(false)}
      />

      {/* Pop-up de Resultado */}
      <AppPopup
        visible={popupResultado.visible}
        type={popupResultado.type}
        title={popupResultado.title}
        message={popupResultado.message}
        confirmText="Entendido"
        onConfirm={() => {
          setPopupResultado((prev) => ({ ...prev, visible: false }));
          if (popupResultado.type === 'success') {
            router.back();
          }
        }}
        onDismiss={() => setPopupResultado((prev) => ({ ...prev, visible: false }))}
      />

      {/* Modal Dropdown Picker */}
      <Modal
        visible={modalPickerVisible}
        transparent
        animationType="fade"
        onRequestClose={() => setModalPickerVisible(false)}
      >
        <TouchableOpacity
          style={styles.modalOverlay}
          activeOpacity={1}
          onPress={() => setModalPickerVisible(false)}
        >
          <Surface style={styles.modalContent} elevation={4}>
            <Text variant="titleMedium" style={styles.modalTitle}>Selecione a Próxima Rota</Text>
            {opcoesRotas.map((opt) => (
              <TouchableOpacity
                key={opt.value}
                style={styles.optionRow}
                onPress={() => {
                  setProximaRotaId(opt.value);
                  setModalPickerVisible(false);
                }}
              >
                <Text style={styles.optionText}>{opt.label}</Text>
              </TouchableOpacity>
            ))}
          </Surface>
        </TouchableOpacity>
      </Modal>

      <ScrollView contentContainerStyle={styles.scrollContent} showsVerticalScrollIndicator={false}>
        {/* Título & Descrição */}
        <Text variant="titleMedium" style={styles.sectionTitle}>Configurar alternância</Text>
        <Text variant="bodyMedium" style={styles.descriptionText}>
          Defina a rota do primeiro veículo para girar o restante da frota automaticamente.
        </Text>

        {/* Dropdown Field */}
        <View style={styles.inputBox}>
          <Text variant="labelMedium" style={styles.inputLabel}>
            {onibusInicial
              ? `${onibusInicial.apelido || onibusInicial.placa} ➔ próxima rota *`
              : 'Ônibus inicial ➔ próxima rota *'}
          </Text>
          <TouchableOpacity
            style={styles.selectBox}
            onPress={() => setModalPickerVisible(true)}
          >
            <View style={styles.selectLeftRow}>
              <RefreshCw size={20} color="#191C20" />
              <Text style={styles.selectText}>{getLabelRota(proximaRotaId)}</Text>
            </View>
            <ChevronDown size={20} color="#666" />
          </TouchableOpacity>
        </View>

        {/* Prévia do Novo Ciclo */}
        <Text variant="titleMedium" style={styles.sectionTitle}>
          Prévia do novo ciclo (ativo a partir de {formatarData(dataInicioCiclo)})
        </Text>

        {/* Alerta de Capacidade Dotted Badge */}
        <Surface style={styles.alertNoticeBadge} elevation={0}>
          <Text style={styles.alertNoticeText}>
            {veiculosNoCiclo} veículo(s) no ciclo • {totalAlertas} alerta(s) de capacidade na prévia
          </Text>
        </Surface>

        {/* Lista da Prévia */}
        <View style={styles.previaList}>
          {previa?.escalas?.[0]?.itens ? (
            previa.escalas[0].itens.map((item, idx) => (
              <Surface key={`${item.onibus_id}-${idx}`} style={styles.itemCard} elevation={0}>
                <View style={styles.itemRow}>
                  <View style={styles.iconBox}>
                    <Bus size={24} color="#191C20" />
                  </View>
                  <View style={styles.textCol}>
                    <View style={styles.onibusHeaderRow}>
                      <Text variant="titleMedium" style={styles.onibusTitle}>
                        {item.onibus_id}
                      </Text>
                      {item.alerta_capacidade && (
                        <Text style={styles.alertaTextCard}>
                          Atenção: capacidade (sentado+em pé) pode não atender
                        </Text>
                      )}
                    </View>
                    <Text variant="bodySmall" style={styles.rotaText}>
                      Para: {item.rota_nome} ({item.turno})
                    </Text>
                  </View>
                </View>
              </Surface>
            ))
          ) : (
            <Surface style={styles.itemCard} elevation={0}>
              <Text style={styles.rotaText}>
                {contexto
                  ? 'Não foi possível gerar a prévia com os dados atuais.'
                  : 'Carregando rotas e ônibus ativos...'}
              </Text>
            </Surface>
          )}
        </View>

        {/* Botão Salvar Padrão */}
        <View style={styles.actionContainer}>
          <Button
            mode="contained"
            onPress={handleIniciarSalvar}
            loading={isLoading}
            disabled={isLoading}
            style={styles.btnSalvar}
            contentStyle={styles.btnContent}
            buttonColor="#3E5F90"
            icon={() => <RefreshCcw size={20} color="#FFF" />}
          >
            Salvar novo padrão de rodízio
          </Button>
        </View>
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    paddingTop: 60,
  },
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingHorizontal: 20,
    marginBottom: 20,
    gap: 12,
  },
  headerTitle: {
    fontWeight: 'bold',
    color: '#191C20',
    fontSize: 22,
  },
  scrollContent: {
    paddingHorizontal: 24,
    paddingBottom: 40,
  },
  sectionTitle: {
    fontWeight: 'bold',
    color: '#191C20',
    fontSize: 18,
    marginBottom: 8,
  },
  descriptionText: {
    color: '#43474E',
    lineHeight: 20,
    marginBottom: 20,
  },
  inputBox: {
    marginBottom: 28,
  },
  inputLabel: {
    color: '#43474E',
    marginBottom: 6,
  },
  selectBox: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingHorizontal: 16,
    paddingVertical: 14,
    backgroundColor: '#FFF',
    borderWidth: 1,
    borderColor: '#74777F',
    borderRadius: 8,
  },
  selectLeftRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 12,
  },
  selectText: {
    fontSize: 15,
    color: '#191C20',
  },
  alertNoticeBadge: {
    borderWidth: 1.5,
    borderColor: '#B5651D',
    borderStyle: 'dashed',
    borderRadius: 20,
    paddingHorizontal: 16,
    paddingVertical: 10,
    alignItems: 'center',
    marginBottom: 20,
    backgroundColor: '#FFF8F0',
  },
  alertNoticeText: {
    color: '#8A5200',
    fontWeight: 'bold',
    fontSize: 13,
  },
  previaList: {
    gap: 12,
    marginBottom: 36,
  },
  itemCard: {
    backgroundColor: '#F8F9FF',
    borderBottomWidth: 1,
    borderBottomColor: '#E0E2EC',
    paddingVertical: 12,
  },
  itemRow: {
    flexDirection: 'row',
    alignItems: 'flex-start',
    gap: 16,
  },
  iconBox: {
    width: 32,
    paddingTop: 2,
    alignItems: 'center',
  },
  textCol: {
    flex: 1,
  },
  onibusHeaderRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'flex-start',
    marginBottom: 4,
  },
  onibusTitle: {
    fontWeight: 'bold',
    color: '#191C20',
    fontSize: 16,
  },
  alertaTextCard: {
    fontSize: 11,
    fontWeight: 'bold',
    color: '#8B261D',
    maxWidth: '55%',
    textAlign: 'right',
  },
  rotaText: {
    color: '#43474E',
    fontSize: 13,
  },
  actionContainer: {
    marginTop: 12,
  },
  btnSalvar: {
    borderRadius: 24,
  },
  btnContent: {
    height: 52,
    flexDirection: 'row',
    gap: 8,
  },
  modalOverlay: {
    flex: 1,
    backgroundColor: 'rgba(0,0,0,0.5)',
    justifyContent: 'center',
    paddingHorizontal: 32,
  },
  modalContent: {
    backgroundColor: '#FFF',
    borderRadius: 16,
    padding: 24,
  },
  modalTitle: {
    fontWeight: 'bold',
    color: '#191C20',
    marginBottom: 16,
  },
  optionRow: {
    paddingVertical: 14,
    borderBottomWidth: 1,
    borderBottomColor: '#E0E2EC',
  },
  optionText: {
    fontSize: 16,
    color: '#191C20',
  },
});
