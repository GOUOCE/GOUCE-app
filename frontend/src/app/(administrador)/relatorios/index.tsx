import React, { useEffect, useState } from 'react';
import { StyleSheet, View, ScrollView, TouchableOpacity, Modal } from 'react-native';
import { Text, Button, Surface, TextInput } from 'react-native-paper';
import { useRouter } from 'expo-router';
import { ChevronLeft, ChevronDown, Calendar, Filter } from 'lucide-react-native';

import { bairroService } from '@/services/bairroService';
import { faculdadeService } from '@/services/faculdadeService';
import { OpcaoSelect, TipoRelatorio } from '@/services/relatorioService';

const TIPOS_RELATORIO: OpcaoSelect[] = [
  { label: 'Agendamentos e embarques', value: 'agendamentos_embarques' },
  { label: 'Motoristas', value: 'motoristas' },
];

interface ErrosFiltro {
  tipo?: string;
  dataInicial?: string;
  dataFinal?: string;
  geral?: string;
}

function converterParaIso(valor: string): string | null {
  const correspondencia = valor.trim().match(/^(\d{2})\/(\d{2})\/(\d{4})$/);
  if (!correspondencia) return null;

  const [, diaTexto, mesTexto, anoTexto] = correspondencia;
  const dia = Number(diaTexto);
  const mes = Number(mesTexto);
  const ano = Number(anoTexto);
  const data = new Date(ano, mes - 1, dia);

  if (
    data.getFullYear() !== ano ||
    data.getMonth() !== mes - 1 ||
    data.getDate() !== dia
  ) {
    return null;
  }

  return `${ano}-${mesTexto}-${diaTexto}`;
}

export default function FiltrosRelatorioScreen() {
  const router = useRouter();

  const [tipo, setTipo] = useState('');
  const [dataInicial, setDataInicial] = useState('');
  const [dataFinal, setDataFinal] = useState('');
  const [faculdadeId, setFaculdadeId] = useState('');
  const [bairroId, setBairroId] = useState('');
  const [faculdades, setFaculdades] = useState<OpcaoSelect[]>([
    { label: 'Todas as faculdades', value: '' },
  ]);
  const [bairros, setBairros] = useState<OpcaoSelect[]>([
    { label: 'Todos os bairros', value: '' },
  ]);
  const [erros, setErros] = useState<ErrosFiltro>({});
  const [carregandoOpcoes, setCarregandoOpcoes] = useState(true);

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

    async function carregarOpcoes() {
      try {
        const [listaFaculdades, listaBairros] = await Promise.all([
          faculdadeService.listarFaculdades(),
          bairroService.listarBairros(),
        ]);
        if (!ativo) return;

        setFaculdades([
          { label: 'Todas as faculdades', value: '' },
          ...listaFaculdades
            .filter((faculdade) => faculdade.ativo)
            .map((faculdade) => ({
              label: faculdade.sigla
                ? `${faculdade.sigla} - ${faculdade.nome}`
                : faculdade.nome,
              value: String(faculdade.id),
            })),
        ]);
        setBairros([
          { label: 'Todos os bairros', value: '' },
          ...listaBairros
            .filter((bairro) => bairro.ativo)
            .map((bairro) => ({ label: bairro.nome, value: String(bairro.id) })),
        ]);
      } catch {
        if (ativo) {
          setErros((estado) => ({
            ...estado,
            geral: 'Não foi possível carregar faculdades e bairros. Tente novamente.',
          }));
        }
      } finally {
        if (ativo) setCarregandoOpcoes(false);
      }
    }

    carregarOpcoes();
    return () => {
      ativo = false;
    };
  }, []);

  const abrirPicker = (title: string, options: OpcaoSelect[], onSelect: (val: string) => void) => {
    setModalPicker({ visible: true, title, options, onSelect });
  };

  const getLabelPorValor = (options: OpcaoSelect[], val: string) => {
    const achado = options.find((opcao) => opcao.value === val);
    return achado ? achado.label : 'Selecionar';
  };

  const handleGerarRelatorio = () => {
    const proximosErros: ErrosFiltro = {};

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
        bairroId,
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
            {modalPicker.options.map((opcao) => (
              <TouchableOpacity
                key={opcao.value}
                style={styles.optionRow}
                onPress={() => {
                  modalPicker.onSelect(opcao.value);
                  setModalPicker((estado) => ({ ...estado, visible: false }));
                }}
              >
                <Text style={styles.optionText}>{opcao.label}</Text>
              </TouchableOpacity>
            ))}
          </Surface>
        </TouchableOpacity>
      </Modal>

      <ScrollView contentContainerStyle={styles.scrollContent} showsVerticalScrollIndicator={false}>
        <Text variant="headlineSmall" style={styles.pageTitle}>Relatório Quantitativo</Text>
        <Text variant="bodyMedium" style={styles.subtitle}>
          Selecione o tipo de relatório e os parâmetros de filtro desejados para gerar a análise consolidada.
        </Text>

        {erros.geral && <Text style={styles.errorTextDate}>{erros.geral}</Text>}

        <View style={styles.inputBox}>
          <Text variant="labelMedium" style={styles.inputLabel}>Tipo de Relatório *</Text>
          <TouchableOpacity
            style={styles.selectBox}
            onPress={() => abrirPicker('Selecione o Tipo de Relatório', TIPOS_RELATORIO, (valor) => {
              setTipo(valor);
              setErros((estado) => ({ ...estado, tipo: undefined }));
            })}
          >
            <View style={styles.selectLeftRow}>
              <Filter size={20} color="#191C20" />
              <Text style={styles.selectText} numberOfLines={1}>
                {getLabelPorValor(TIPOS_RELATORIO, tipo)}
              </Text>
            </View>
            <ChevronDown size={20} color="#666" />
          </TouchableOpacity>
          {erros.tipo && <Text style={styles.errorTextDate}>{erros.tipo}</Text>}
        </View>

        <View style={styles.datesRow}>
          <View style={styles.dateCol}>
            <Text variant="labelMedium" style={styles.inputLabel}>Data Inicial *</Text>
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
              left={<TextInput.Icon icon={() => <Calendar size={18} color="#666" />} />}
            />
            {erros.dataInicial && <Text style={styles.errorTextDate}>{erros.dataInicial}</Text>}
          </View>

          <View style={styles.dateCol}>
            <Text variant="labelMedium" style={styles.inputLabel}>Data Final *</Text>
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
              left={<TextInput.Icon icon={() => <Calendar size={18} color="#666" />} />}
            />
            {erros.dataFinal && <Text style={styles.errorTextDate}>{erros.dataFinal}</Text>}
          </View>
        </View>

        <View style={styles.inputBox}>
          <Text variant="labelMedium" style={styles.inputLabel}>Faculdade (IES)</Text>
          <TouchableOpacity
            style={styles.selectBox}
            onPress={() => abrirPicker('Selecione a Faculdade', faculdades, setFaculdadeId)}
          >
            <Text style={styles.selectText}>{getLabelPorValor(faculdades, faculdadeId)}</Text>
            <ChevronDown size={20} color="#666" />
          </TouchableOpacity>
        </View>

        <View style={styles.inputBox}>
          <Text variant="labelMedium" style={styles.inputLabel}>Localidade / Bairro</Text>
          <TouchableOpacity
            style={styles.selectBox}
            onPress={() => abrirPicker('Selecione o Bairro', bairros, setBairroId)}
          >
            <Text style={styles.selectText}>{getLabelPorValor(bairros, bairroId)}</Text>
            <ChevronDown size={20} color="#666" />
          </TouchableOpacity>
        </View>

        <View style={styles.actionContainer}>
          <Button
            mode="contained"
            onPress={handleGerarRelatorio}
            disabled={carregandoOpcoes}
            style={styles.btnGerar}
            contentStyle={styles.btnContent}
            buttonColor="#3E5F90"
          >
            Gerar Relatório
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
  pageTitle: {
    fontWeight: 'bold',
    color: '#191C20',
    fontSize: 22,
    marginBottom: 8,
  },
  subtitle: {
    color: '#43474E',
    lineHeight: 20,
    marginBottom: 24,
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
    justifyContent: 'space-between',
    marginBottom: 4,
  },
  dateCol: {
    width: '48%',
  },
  dateInput: {
    backgroundColor: '#FFF',
  },
  errorTextDate: {
    color: '#BA1A1A',
    fontSize: 12,
    fontWeight: 'bold',
    marginBottom: 16,
    marginTop: 4,
  },
  actionContainer: {
    marginTop: 28,
  },
  btnGerar: {
    borderRadius: 8,
  },
  btnContent: {
    height: 52,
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
