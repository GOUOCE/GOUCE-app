import React, { useEffect, useMemo, useState } from 'react';
import { StyleSheet, View, ScrollView, TouchableOpacity, Modal, ActivityIndicator } from 'react-native';
import { Text, Button, Surface, RadioButton } from 'react-native-paper';
import { useRouter, useLocalSearchParams } from 'expo-router';
import { ChevronLeft, Printer } from 'lucide-react-native';

import { AppPopup, PopupType } from '@/components/ui/AppPopup';
import {
  FiltrosRelatorioPayload,
  FormatoExportacao,
  RelatorioTransporteDTO,
  formatarDataRelatorio,
  formatarPercentualRelatorio,
  labelTipoRelatorio,
  relatorioService,
} from '@/services/relatorioService';

interface Feedback {
  visible: boolean;
  type?: PopupType;
  title: string;
  message: string;
}

export default function ResultadoRelatorioScreen() {
  const router = useRouter();
  const params = useLocalSearchParams<{
    tipo?: string;
    dataInicial?: string;
    dataFinal?: string;
    faculdadeId?: string;
  }>();

  const filtros = useMemo<FiltrosRelatorioPayload>(
    () => ({
      tipo: params.tipo || 'geral',
      dataInicial: params.dataInicial || '',
      dataFinal: params.dataFinal || '',
      faculdadeId: params.faculdadeId,
    }),
    [params.tipo, params.dataInicial, params.dataFinal, params.faculdadeId],
  );

  const [relatorio, setRelatorio] = useState<RelatorioTransporteDTO | null>(null);
  const [loading, setLoading] = useState(true);
  const [erroCarregar, setErroCarregar] = useState<string | null>(null);
  const [modalExportarVisible, setModalExportarVisible] = useState(false);
  const [formatoExportacao, setFormatoExportacao] = useState<FormatoExportacao>('pdf');
  const [feedback, setFeedback] = useState<Feedback>({
    visible: false,
    title: '',
    message: '',
  });

  useEffect(() => {
    let ativo = true;

    async function carregar() {
      setLoading(true);
      setErroCarregar(null);
      try {
        const resposta = await relatorioService.gerarRelatorio(filtros);
        if (ativo) setRelatorio(resposta);
      } catch {
        if (ativo) setErroCarregar('Não foi possível gerar o relatório. Verifique os filtros e tente novamente.');
      } finally {
        if (ativo) setLoading(false);
      }
    }

    carregar();
    return () => {
      ativo = false;
    };
  }, [filtros]);

  const semResultados = Boolean(relatorio?.mensagem);

  const handleConfirmarExportacao = async () => {
    setModalExportarVisible(false);
    try {
      const nomeArquivo = await relatorioService.exportarRelatorio(formatoExportacao, filtros);
      setFeedback({
        visible: true,
        type: 'success',
        title: 'Exportação concluída',
        message: `Arquivo ${nomeArquivo} gerado com sucesso.`,
      });
    } catch {
      setFeedback({
        visible: true,
        type: 'error',
        title: 'Erro na exportação',
        message: 'Não foi possível exportar o relatório. Tente novamente.',
      });
    }
  };

  return (
    <View style={[styles.container, { backgroundColor: '#F8F9FF' }]}>
      {/* Header */}
      <View style={styles.header}>
        <TouchableOpacity onPress={() => router.back()}>
          <ChevronLeft size={32} color="#333" />
        </TouchableOpacity>
        <Text variant="headlineSmall" style={styles.headerTitle}>Resultados</Text>
      </View>

      {/* Modal de Exportação */}
      <Modal
        visible={modalExportarVisible}
        transparent
        animationType="fade"
        onRequestClose={() => setModalExportarVisible(false)}
      >
        <TouchableOpacity
          style={styles.modalOverlay}
          activeOpacity={1}
          onPress={() => setModalExportarVisible(false)}
        >
          <Surface style={styles.modalContent} elevation={4}>
            <Text variant="titleLarge" style={styles.modalExportTitle}>Exportar Relatório</Text>
            <Text variant="bodyMedium" style={styles.modalExportSub}>
              Selecione o formato de exportação do relatório
            </Text>

            <RadioButton.Group
              onValueChange={(valor) => setFormatoExportacao(valor as FormatoExportacao)}
              value={formatoExportacao}
            >
              <TouchableOpacity style={styles.radioRow} onPress={() => setFormatoExportacao('pdf')}>
                <RadioButton value="pdf" color="#3E5F90" />
                <Text style={styles.radioLabel}>PDF</Text>
              </TouchableOpacity>

              <TouchableOpacity style={styles.radioRow} onPress={() => setFormatoExportacao('planilha')}>
                <RadioButton value="planilha" color="#3E5F90" />
                <Text style={styles.radioLabel}>Planilha (.csv)</Text>
              </TouchableOpacity>
            </RadioButton.Group>

            <View style={styles.modalActionsRow}>
              <TouchableOpacity onPress={() => setModalExportarVisible(false)}>
                <Text style={styles.btnCancelText}>Cancelar</Text>
              </TouchableOpacity>
              <TouchableOpacity onPress={handleConfirmarExportacao}>
                <Text style={styles.btnConfirmText}>Exportar</Text>
              </TouchableOpacity>
            </View>
          </Surface>
        </TouchableOpacity>
      </Modal>

      <AppPopup
        visible={feedback.visible}
        type={feedback.type}
        title={feedback.title}
        message={feedback.message}
        confirmText="Entendido"
        onConfirm={() => setFeedback((estado) => ({ ...estado, visible: false }))}
        onDismiss={() => setFeedback((estado) => ({ ...estado, visible: false }))}
      />

      <ScrollView contentContainerStyle={styles.scrollContent} showsVerticalScrollIndicator={false}>
        {/* Chips dos Filtros Selecionados */}
        <View style={styles.chipsRow}>
          <Surface style={styles.chip} elevation={0}>
            <Text style={styles.chipText}>
              {relatorio ? labelTipoRelatorio(relatorio.filtros.tipo) : labelTipoRelatorio(filtros.tipo)}
            </Text>
          </Surface>
          <Surface style={styles.chip} elevation={0}>
            <Text style={styles.chipText}>
              {relatorio
                ? `${formatarDataRelatorio(relatorio.filtros.data_inicio)} a ${formatarDataRelatorio(relatorio.filtros.data_fim)}`
                : `${formatarDataRelatorio(filtros.dataInicial)} a ${formatarDataRelatorio(filtros.dataFinal)}`}
            </Text>
          </Surface>
          <Surface style={styles.chip} elevation={0}>
            <Text style={styles.chipText}>
              {relatorio?.filtros.faculdade_nome || 'Todas as faculdades'}
            </Text>
          </Surface>
        </View>

        {loading ? (
          <View style={styles.loadingBox}>
            <ActivityIndicator size="large" color="#3E5F90" />
          </View>
        ) : erroCarregar ? (
          <View style={styles.emptyContainer}>
            <Text variant="bodyLarge" style={styles.emptyText}>{erroCarregar}</Text>
          </View>
        ) : semResultados ? (
          <View style={styles.emptyContainer}>
            <Text variant="bodyLarge" style={styles.emptyText}>{relatorio?.mensagem}</Text>
          </View>
        ) : relatorio ? (
          <View style={styles.resultsContent}>
            {/* Seção Resultado Geral */}
            <Text variant="titleMedium" style={styles.sectionTitle}>Resultado geral</Text>
            <Surface style={styles.consolidadoCard} elevation={0}>
              <View style={styles.gridRow}>
                <View style={styles.gridCol}>
                  <Text style={styles.cardLabel}>Agendamentos</Text>
                  <Text style={styles.cardValue}>{relatorio.total_agendamentos}</Text>
                </View>
                <View style={styles.gridCol}>
                  <Text style={styles.cardLabel}>Embarques</Text>
                  <Text style={styles.cardValue}>
                    {relatorio.total_embarques} ({formatarPercentualRelatorio(relatorio.taxa_comparecimento)})
                  </Text>
                </View>
              </View>

              <View style={styles.gridRow}>
                <View style={styles.gridCol}>
                  <Text style={styles.cardLabel}>Faltas registradas</Text>
                  <Text style={styles.cardValue}>
                    {relatorio.total_faltas} ({formatarPercentualRelatorio(relatorio.taxa_faltas)})
                  </Text>
                </View>
                <View style={styles.gridCol}>
                  <Text style={styles.cardLabel}>Rota com maior demanda</Text>
                  <Text style={styles.cardValue}>{relatorio.rota_maior_demanda}</Text>
                </View>
              </View>
            </Surface>

            {/* Seção Dias Trabalhados por Motorista */}
            {relatorio.motoristas.length > 0 && (
              <>
                <Text variant="titleMedium" style={styles.sectionTitle}>Dias trabalhados por motorista</Text>
                <Surface style={styles.motoristasCard} elevation={0}>
                  {relatorio.motoristas.map((motorista, indice) => (
                    <View
                      key={`${motorista.nome}-${indice}`}
                      style={[styles.motoristaRow, indice > 0 && styles.rowBorder]}
                    >
                      <Text style={styles.motNome}>{motorista.nome}</Text>
                      <Text style={styles.motSub}>
                        {motorista.dias_trabalhados} dias • {motorista.rotas_alocadas}
                      </Text>
                    </View>
                  ))}
                </Surface>
              </>
            )}

            {/* Botão Exportar */}
            <View style={styles.exportContainer}>
              <Button
                mode="outlined"
                onPress={() => setModalExportarVisible(true)}
                style={styles.btnExportar}
                contentStyle={styles.btnContent}
                textColor="#00639A"
                icon={() => <Printer size={20} color="#00639A" />}
              >
                Exportar
              </Button>
            </View>
          </View>
        ) : null}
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
    marginBottom: 16,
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
  chipsRow: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 8,
    marginBottom: 24,
  },
  chip: {
    backgroundColor: '#DCE3F9',
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: 8,
  },
  chipText: {
    color: '#191C20',
    fontSize: 13,
    fontWeight: '500',
  },
  loadingBox: {
    paddingVertical: 60,
    alignItems: 'center',
  },
  emptyContainer: {
    paddingVertical: 80,
    justifyContent: 'center',
    alignItems: 'center',
  },
  emptyText: {
    textAlign: 'center',
    color: '#43474E',
    fontWeight: '500',
    fontSize: 16,
  },
  resultsContent: {
    gap: 20,
  },
  sectionTitle: {
    fontWeight: 'bold',
    color: '#191C20',
    fontSize: 18,
    marginTop: 8,
  },
  consolidadoCard: {
    backgroundColor: '#F1F3F9',
    borderRadius: 16,
    padding: 20,
    gap: 16,
  },
  gridRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
  },
  gridCol: {
    width: '48%',
  },
  cardLabel: {
    fontSize: 12,
    color: '#74777F',
    marginBottom: 2,
  },
  cardValue: {
    fontSize: 15,
    fontWeight: 'bold',
    color: '#191C20',
  },
  motoristasCard: {
    backgroundColor: '#F8F9FF',
    borderRadius: 12,
    padding: 16,
    borderWidth: 1,
    borderColor: '#E0E2EC',
  },
  motoristaRow: {
    paddingVertical: 10,
  },
  rowBorder: {
    borderTopWidth: 1,
    borderTopColor: '#E0E2EC',
  },
  motNome: {
    fontWeight: 'bold',
    color: '#191C20',
    fontSize: 15,
    marginBottom: 2,
  },
  motSub: {
    color: '#74777F',
    fontSize: 13,
  },
  exportContainer: {
    marginTop: 16,
  },
  btnExportar: {
    borderRadius: 24,
    borderColor: '#00639A',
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
  modalExportTitle: {
    fontWeight: 'bold',
    color: '#191C20',
    marginBottom: 4,
  },
  modalExportSub: {
    color: '#74777F',
    marginBottom: 16,
  },
  radioRow: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingVertical: 8,
  },
  radioLabel: {
    fontSize: 16,
    color: '#191C20',
  },
  modalActionsRow: {
    flexDirection: 'row',
    justifyContent: 'flex-end',
    gap: 24,
    marginTop: 24,
  },
  btnCancelText: {
    color: '#00639A',
    fontWeight: 'bold',
    fontSize: 16,
  },
  btnConfirmText: {
    color: '#00639A',
    fontWeight: 'bold',
    fontSize: 16,
  },
});
