import React, { useRef, useState } from 'react';
import { ActivityIndicator, KeyboardAvoidingView, Platform, ScrollView, StyleSheet, TouchableOpacity, View } from 'react-native';
import { Button, Text } from 'react-native-paper';
import { useFocusEffect, useLocalSearchParams, useRouter } from 'expo-router';
import { Controller, useForm, useWatch } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { ChevronLeft } from 'lucide-react-native';

import {
  avisoSchema,
  AvisoFormData,
  AvisoFormInput,
  DESCRICAO_MAX,
  TITULO_MAX,
} from '@/schemas/avisoSchema';
import { avisoService } from '@/services/avisoService';
import { AppPopup, PopupType } from '@/components/ui/AppPopup';
import { CampoTextoRotulado } from '@/components/ui/CampoTextoRotulado';
import { getErrorMessage } from '@/utils/errorUtils';

const LISTA = '/(administrador)/avisos';

export default function FormularioAvisoScreen() {
  const router = useRouter();
  const { id } = useLocalSearchParams<{ id?: string }>();
  const avisoId = id ? Number(id) : null;
  const editando = avisoId !== null && Number.isFinite(avisoId);

  const [carregando, setCarregando] = useState(false);
  const [enviando, setEnviando] = useState(false);
  const enviandoRef = useRef(false); // trava o toque duplo antes de o estado atualizar

  const [popup, setPopup] = useState<{
    visible: boolean;
    type?: PopupType;
    title: string;
    message: string;
    confirmText?: string;
    cancelText?: string;
    confirmColor?: string;
    onConfirm?: () => void;
    onFechar?: () => void;
  }>({ visible: false, title: '', message: '' });

  const showPopup = (config: Omit<typeof popup, 'visible'>) => setPopup({ ...config, visible: true });
  const closePopup = () => setPopup((prev) => ({ ...prev, visible: false }));

  const {
    control,
    handleSubmit,
    reset,
    formState: { errors, isDirty },
  } = useForm<AvisoFormInput, unknown, AvisoFormData>({
    resolver: zodResolver(avisoSchema),
    mode: 'onSubmit', // os erros só aparecem ao tocar em Publicar; depois somem ao corrigir
    reValidateMode: 'onChange',
    defaultValues: { titulo: '', descricao: '' },
  });

  const titulo = useWatch({ control, name: 'titulo' }) ?? '';
  const descricao = useWatch({ control, name: 'descricao' }) ?? '';

  // Fecha o formulário e volta para a lista que já está na pilha. Um replace abriria uma
  // segunda cópia do Mural de Avisos e o botão de voltar teria que ser tocado duas vezes.
  const irParaLista = () => {
    closePopup();
    if (router.canGoBack()) router.back();
    else router.replace(LISTA as any);
  };

  // A tela fica montada na pilha: ao voltar a ela, o formulário recomeça limpo ou com o aviso a editar.
  useFocusEffect(
    React.useCallback(() => {
      let ativo = true;
      reset({ titulo: '', descricao: '' });
      if (!editando) return undefined;

      (async () => {
        setCarregando(true);
        try {
          const lista = await avisoService.listarAvisos();
          if (!ativo) return;
          const aviso = lista.find((item) => item.id === avisoId);
          if (!aviso) {
            showPopup({
              type: 'error',
              title: 'Aviso não encontrado',
              message: 'Este aviso não existe mais ou já foi inativado.',
              confirmText: 'Entendido',
              onConfirm: irParaLista,
              onFechar: irParaLista,
            });
            return;
          }
          reset({ titulo: aviso.titulo, descricao: aviso.descricao });
        } catch (erro) {
          if (!ativo) return;
          showPopup({
            type: 'error',
            title: 'Erro de Conexão',
            message: getErrorMessage(erro, 'Não foi possível carregar o aviso.'),
            confirmText: 'Entendido',
            onConfirm: irParaLista,
            onFechar: irParaLista,
          });
        } finally {
          if (ativo) setCarregando(false);
        }
      })();

      return () => {
        ativo = false;
      };
      // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [avisoId, editando, reset]),
  );

  const voltar = () => {
    if (!isDirty) {
      irParaLista();
      return;
    }
    showPopup({
      type: 'warning',
      title: 'Sair desta tela?',
      message: 'As alterações não salvas serão perdidas.',
      confirmText: 'Sim, sair',
      cancelText: 'Continuar aqui',
      confirmColor: '#B00020',
      onConfirm: irParaLista,
    });
  };

  const salvar = async (dados: AvisoFormData) => {
    if (enviandoRef.current) return;
    enviandoRef.current = true;
    setEnviando(true);
    try {
      if (editando) {
        await avisoService.editarAviso(avisoId as number, dados);
      } else {
        await avisoService.publicarAviso(dados);
      }
      // Não limpa os campos: o formulário é fechado em seguida, e limpá-los fazia a tela sair
      // deslizando em branco. Um novo aviso sempre abre um formulário novo e vazio.
      showPopup({
        type: 'success',
        title: 'Mural de Avisos',
        message: editando ? 'Aviso atualizado com sucesso' : 'Aviso publicado com sucesso',
        confirmText: 'OK',
        onConfirm: irParaLista,
        onFechar: irParaLista,
      });
    } catch (erro: any) {
      // Sem resposta da API é falha de conexão; o texto digitado continua na tela.
      showPopup({
        type: 'error',
        title: erro?.response ? 'Não foi possível salvar' : 'Erro de Conexão',
        message: getErrorMessage(erro, 'Não foi possível salvar o aviso.'),
        confirmText: 'Entendido',
      });
    } finally {
      enviandoRef.current = false;
      setEnviando(false);
    }
  };

  return (
    <KeyboardAvoidingView
      style={styles.container}
      behavior={Platform.OS === 'ios' ? 'padding' : undefined}
    >
      <View style={styles.header}>
        <TouchableOpacity onPress={voltar} accessibilityLabel="Voltar" testID="aviso-voltar">
          <ChevronLeft size={32} color="#333" />
        </TouchableOpacity>
        <Text variant="headlineSmall" style={styles.headerTitle}>
          {editando ? 'Editar Aviso' : 'Novo Aviso'}
        </Text>
      </View>

      <AppPopup
        visible={popup.visible}
        type={popup.type}
        title={popup.title}
        message={popup.message}
        confirmText={popup.confirmText}
        cancelText={popup.cancelText}
        confirmColor={popup.confirmColor}
        onConfirm={popup.onConfirm}
        onDismiss={popup.onFechar ?? closePopup}
      />

      <ScrollView
        contentContainerStyle={styles.scrollContent}
        keyboardShouldPersistTaps="handled"
        showsVerticalScrollIndicator={false}
      >
        {carregando ? (
          <ActivityIndicator style={styles.carregando} color="#3e5f90" />
        ) : (
          <>
            <View style={styles.campo}>
              <Controller
                control={control}
                name="titulo"
                render={({ field: { onChange, value } }) => (
                  <CampoTextoRotulado
                    rotulo="Título *"
                    placeholder="Título do aviso"
                    value={value ?? ''}
                    // Enter no título vira espaço: ele é um texto de uma linha só
                    onChangeText={(texto) => onChange(texto.replace(/\r?\n/g, ' '))}
                    maxLength={TITULO_MAX}
                    multiline
                    error={!!errors.titulo}
                    testID="aviso-titulo"
                    contentStyle={styles.conteudoTitulo}
                    style={[styles.input, styles.inputTitulo]}
                  />
                )}
              />
              <View style={styles.rodapeCampo}>
                <Text style={styles.erro} testID="aviso-titulo-erro">
                  {errors.titulo?.message ?? ''}
                </Text>
                <Text style={[styles.contador, titulo.length >= TITULO_MAX && styles.contadorNoLimite]}>
                  {titulo.length}/{TITULO_MAX}
                </Text>
              </View>
            </View>

            <View style={styles.campo}>
              <Controller
                control={control}
                name="descricao"
                render={({ field: { onChange, value } }) => (
                  <CampoTextoRotulado
                    rotulo="Descrição *"
                    placeholder="Digite a mensagem do comunicado..."
                    value={value ?? ''}
                    onChangeText={onChange}
                    maxLength={DESCRICAO_MAX}
                    multiline
                    error={!!errors.descricao}
                    testID="aviso-descricao"
                    style={[styles.input, styles.inputDescricao]}
                  />
                )}
              />
              <View style={styles.rodapeCampo}>
                <Text style={styles.erro} testID="aviso-descricao-erro">
                  {errors.descricao?.message ?? ''}
                </Text>
                <Text
                  style={[styles.contador, descricao.length >= DESCRICAO_MAX && styles.contadorNoLimite]}
                >
                  {descricao.length}/{DESCRICAO_MAX}
                </Text>
              </View>
            </View>

            <Button
              mode="contained"
              onPress={() => {
                void handleSubmit(salvar)();
              }}
              loading={enviando}
              disabled={enviando}
              testID="aviso-publicar"
              style={styles.botao}
              contentStyle={styles.botaoConteudo}
            >
              {editando ? 'Salvar' : 'Publicar'}
            </Button>
          </>
        )}
      </ScrollView>
    </KeyboardAvoidingView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, paddingTop: 60, backgroundColor: '#F8F9FF' },
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingHorizontal: 20,
    marginBottom: 24,
    gap: 12,
  },
  headerTitle: { fontWeight: 'bold', color: '#333', flex: 1 },
  scrollContent: { paddingHorizontal: 24, paddingBottom: 40 },
  carregando: { marginTop: 40 },
  campo: { marginBottom: 12 },
  input: { backgroundColor: '#fff' },
  // Altura fixa: o texto longo rola por dentro do campo e não empurra nem vaza do layout
  inputTitulo: { height: 96 },
  // Aproxima o primeiro texto do rótulo na borda (só no título; a descrição fica como está)
  conteudoTitulo: { paddingTop: 13, paddingBottom: 8 },
  inputDescricao: { height: 220 },
  rodapeCampo: { flexDirection: 'row', justifyContent: 'space-between', marginTop: 4, gap: 8 },
  erro: { flex: 1, color: '#B00020', fontSize: 12 },
  contador: { color: '#74777F', fontSize: 12 },
  contadorNoLimite: { color: '#B00020', fontWeight: 'bold' },
  botao: { marginTop: 16, borderRadius: 28, backgroundColor: '#3e5f90' },
  botaoConteudo: { height: 52 },
});
