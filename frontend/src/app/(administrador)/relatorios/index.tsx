import React, { useState, useEffect } from 'react';
import { StyleSheet, View, ScrollView, TouchableOpacity, Modal } from 'react-native';
import { Text, Button, Surface, TextInput } from 'react-native-paper';
import { useRouter } from 'expo-router';
import { ChevronLeft, ChevronDown, ClipboardList, Building2 } from 'lucide-react-native';

import {
  relatorioService,
  ErrosForm,
  TipoRelatorio,
  OpcaoSelect,
} from '@/services/relatorioService';

export default function FiltrosRelatorioScreen() {
  const router = useRouter();

  const [tipo, setTipo] = useState<TipoRelatorio>('geral');
  const [dataInicial, setDataInicial] = useState('01/09/2026');
  const [dataFinal, setDataFinal] = useState('20/10/2026');
  const [faculdadeId, setFaculdadeId] = useState('todas');

  const [tiposRelatorio, setTiposRelatorio] = useState<OpcaoSelect[]>([]);
  const [faculdades, setFaculdades] = useState<OpcaoSelect[]>([]);

  const [erros, setErros] = useState<ErrosForm>({});
  const [carregandoOpcoes, setCarregandoOpcoes] = useState(false);

  // Modal Dropdown
  const [modalPicker, setModalPicker] = useState<{
    visible: boolean;
    title: string;
    options: OpcaoSelect[];
    onSelect: (val: string) => void;
  }>({
    visible: false,
    title: '',
    options: [],
    onSelect: () => {},
  });

  useEffect(() => {
    let ativo = true;
    async function carregar() {
      setCarregandoOpcoes(true);
      try {
        const dados = await relatorioService.obterOpcoesFiltros();
        if (ativo) {
          setTiposRelatorio(dados.tiposRelatorio || []);
          setFaculdades(dados.faculdades || []);
        }
      } finally {
        if (ativo) {
          setCarregandoOpcoes(false);
        }
      }
    }
    carregar();
    return () => {
      ativo = false;
    };
  }, []);

  const abrirPicker = (title: string, options: OpcaoSelect[], onSelect: (val: string) => void) => {
    setModalPicker({ visible: true, title, options, onSelect });
  };

  const getLabelPorValor = (options: OpcaoSelect[], val: string) => {
    const achado = options.find((o) => o.value === val);
    return achado ? achado.label : 'Selecionar';
  };

  const converterParaDate = (strData: string): Date | null => {
    const partesBarra = strData.split('/');
    if (partesBarra.length === 3) {
      const [dia, mes, ano] = partesBarra.map(Number);
      if (dia && mes && ano && ano > 1900) {
        return new Date(ano, mes - 1, dia);
      }
    }

    const partesHifen = strData.split('-');
    if (partesHifen.length === 3) {
      const [ano, mes, dia] = partesHifen.map(Number);
      if (dia && mes && ano && ano > 1900) {
        return new Date(ano, mes - 1, dia);
      }
    }

    return null;
  };

  const converterParaIso = (strData: string): string | null => {
    const d = converterParaDate(strData);
    if (!d || isNaN(d.getTime())) return null;
    const ano = d.getFullYear();
    const mes = String(d.getMonth() + 1).padStart(2, '0');
    const dia = String(d.getDate()).padStart(2, '0');
    return `${ano}-${mes}-${dia}`;
  };

  const handleGerarRelatorio = () => {
    const proximosErros: ErrosForm = {};

    if (!tipo) proximosErros.tipo = 'Selecione o tipo de relatório.';

    const inicioIso = converterParaIso(dataInicial);
    const fimIso = converterParaIso(dataFinal);

    if (!dataInicial.trim()) {
      proximosErros.dataInicial = 'Data inicial obrigatória.';
    } else if (!inicioIso) {
      proximosErros.dataInicial = 'Use o formato DD/MM/YYYY.';
    }

    if (!dataFinal.trim()) {
      proximosErros.dataFinal = 'Data final obrigatória.';
    } else if (!fimIso) {
      proximosErros.dataFinal = 'Use o formato DD/MM/YYYY.';
    }

    if (inicioIso && fimIso && inicioIso > fimIso) {
      proximosErros.dataFinal = 'Data final não pode ser anterior à data inicial.';
    }

    setErros(proximosErros);
    if (Object.keys(proximosErros).length > 0) return;

    router.push({
      pathname: '/(administrador)/relatorios/resultado',
      params: {
        tipo: tipo as TipoRelatorio,
        dataInicial: inicioIso as string,
        dataFinal: fimIso as string,
        faculdadeId,
      },
    });
  };

  return (
    <View style={[styles.container, { backgroundColor: '#F8F9FF' }]}>
      <View style={styles.header}>
        <TouchableOpacity onPress={() => router.back()}>
          <ChevronLeft size={32} color="#333" />
        </TouchableOpacity>
        <Text variant="headlineSmall" style={styles.headerTitle}>Relatórios</Text>
      </View>

      <Modal
        visible={modalPicker.visible}
        transparent
        animationType="fade"
        onRequestClose={() => setModalPicker((estado) => ({ ...estado, visible: false }))}
      >
        <TouchableOpacity
          style={styles.modalOverlay}
          activeOpacity={1}
          onPress={() => setModalPicker((estado) => ({ ...estado, visible: false }))}
        >
          <Surface style={styles.modalContent} elevation={4}>
            <Text variant="titleMedium" style={styles.modalTitle}>{modalPicker.title}</Text>
            {modalPicker.options.map((opt) => (
              <TouchableOpacity
                key={opt.value}
                style={styles.optionRow}
                onPress={() => {
                  modalPicker.onSelect(opt.value);
                  setModalPicker((estado) => ({ ...estado, visible: false }));
                }}
              >
                <Text style={styles.optionText}>{opt.label}</Text>
              </TouchableOpacity>
            ))}
          </Surface>
        </TouchableOpacity>
      </Modal>

      <ScrollView contentContainerStyle={styles.scrollContent} showsVerticalScrollIndicator={false}>
        {/* Tipo */}
        <View style={styles.inputBox}>
          <Text variant="labelMedium" style={styles.inputLabel}>Tipo *</Text>
          <TouchableOpacity
            style={styles.selectBox}
            onPress={() => abrirPicker('Selecione o Tipo de Relatório', tiposRelatorio, setTipo as any)}
          >
            <View style={styles.selectLeftRow}>
              <Text style={styles.selectText} numberOfLines={1}>{getLabelPorValor(tiposRelatorio, tipo)}</Text>
            </View>
            <ChevronDown size={20} color="#666" />
          </TouchableOpacity>
          {erros.tipo && <Text style={styles.errorTextDate}>{erros.tipo}</Text>}
        </View>

        {/* Início e Fim com 'até' centralizado */}
        <View style={styles.datesRow}>
          <View style={styles.dateCol}>
            <Text variant="labelMedium" style={styles.inputLabel}>Início *</Text>
            <TextInput
              mode="outlined"
              value={dataInicial}
              onChangeText={(texto) => {
                setDataInicial(texto);
                setErros((estado) => ({ ...estado, dataInicial: undefined, dataFinal: undefined }));
              }}
              placeholder="DD/MM/YYYY"
              style={styles.dateInput}
              outlineColor={erros.dataInicial ? '#BA1A1A' : '#74777F'}
              activeOutlineColor={erros.dataInicial ? '#BA1A1A' : '#3E5F90'}
            />
            {erros.dataInicial && <Text style={styles.errorTextDate}>{erros.dataInicial}</Text>}
          </View>

          <Text style={styles.ateText}>até</Text>

          <View style={styles.dateCol}>
            <Text variant="labelMedium" style={styles.inputLabel}>Fim *</Text>
            <TextInput
              mode="outlined"
              value={dataFinal}
              onChangeText={(texto) => {
                setDataFinal(texto);
                setErros((estado) => ({ ...estado, dataFinal: undefined }));
              }}
              placeholder="DD/MM/YYYY"
              style={styles.dateInput}
              outlineColor={erros.dataFinal ? '#BA1A1A' : '#74777F'}
              activeOutlineColor={erros.dataFinal ? '#BA1A1A' : '#3E5F90'}
            />
            {erros.dataFinal && <Text style={styles.errorTextDate}>{erros.dataFinal}</Text>}
          </View>
        </View>

        {/* Faculdade */}
        <View style={styles.inputBox}>
          <Text variant="labelMedium" style={styles.inputLabel}>Faculdade *</Text>
          <TouchableOpacity
            style={styles.selectBox}
            onPress={() => abrirPicker('Selecione a Faculdade', faculdades, setFaculdadeId)}
          >
            <View style={styles.selectLeftRow}>
              <Building2 size={20} color="#191C20" />
              <Text style={styles.selectText}>{getLabelPorValor(faculdades, faculdadeId)}</Text>
            </View>
            <ChevronDown size={20} color="#666" />
          </TouchableOpacity>
        </View>

        {/* Botão Gerar Relatório */}
        <View style={styles.actionContainer}>
          <Button
            mode="contained"
            onPress={handleGerarRelatorio}
            disabled={carregandoOpcoes}
            style={styles.btnGerar}
            contentStyle={styles.btnContent}
            buttonColor="#3E5F90"
          >
            Gerar relatório
          </Button>
        </View>

        {/* Ilustração e Instrução Inicial (Fiel ao Protótipo) */}
        <View style={styles.initialStateBox}>
          <ClipboardList size={80} color="#74777F" />
          <Text style={styles.initialStateText}>
            Preencha os filtros acima e toque em gerar relatório para visualizar os dados.
          </Text>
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
  inputBox: {
    marginBottom: 20,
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
    flex: 1,
  },
  selectText: {
    fontSize: 15,
    color: '#191C20',
  },
  datesRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    marginBottom: 20,
  },
  dateCol: {
    width: '43%',
  },
  ateText: {
    fontSize: 14,
    color: '#43474E',
    marginTop: 20,
  },
  dateInput: {
    backgroundColor: '#FFF',
  },
  errorTextDate: {
    color: '#BA1A1A',
    fontSize: 12,
    fontWeight: 'bold',
    marginTop: 4,
  },
  actionContainer: {
    marginTop: 12,
    marginBottom: 40,
  },
  btnGerar: {
    borderRadius: 24,
  },
  btnContent: {
    height: 52,
  },
  initialStateBox: {
    alignItems: 'center',
    justifyContent: 'center',
    paddingHorizontal: 32,
    paddingVertical: 20,
    gap: 16,
  },
  initialStateText: {
    textAlign: 'center',
    color: '#43474E',
    fontSize: 14,
    lineHeight: 20,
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
