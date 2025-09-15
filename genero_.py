from kivy.app import App
from kivy.uix.screenmanager import ScreenManager, Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.uix.popup import Popup
from kivy.metrics import dp
import sqlite3

# Cores
COR_FUNDO = (94/255, 5/255, 30/255, 1)
COR_TEXTO = (1, 1, 1, 1)
COR_BOTAO = (212/255, 6/255, 75/255, 1)
COR_BOTAO_SECUNDARIO = (150/255, 0/255, 50/255, 1)

class TelaBase(Screen):
    """Classe base para todas as telas com funcionalidades comuns"""
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.layout = BoxLayout(orientation='vertical', padding=dp(20), spacing=dp(10))
        self.add_widget(self.layout)
    
    def criar_popup(self, titulo, mensagem):
        """Cria um popup com mensagem"""
        content = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10))
        content.add_widget(Label(text=mensagem, color=(0, 0, 0, 1)))
        
        btn = Button(text='Fechar', size_hint_y=None, height=dp(40),
                    background_color=COR_BOTAO, color=COR_TEXTO)
        
        popup = Popup(title=titulo, content=content, size_hint=(0.8, 0.4),
                     background_color=COR_FUNDO)
        
        btn.bind(on_press=popup.dismiss)
        content.add_widget(btn)
        popup.open()

class CadastroScreen(TelaBase):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.construir_interface()
    
    def construir_interface(self):
        """Constrói a interface da tela de cadastro"""
        # Título
        self.layout.add_widget(Label(
            text='Cadastro de Filmes', size_hint_y=None, height=dp(40),
            font_size='24sp', bold=True, color=COR_TEXTO
        ))
        
        # Campos de entrada
        self.titulo_input = self.criar_campo_texto('Título do filme')
        self.genero_input = self.criar_campo_texto('Gênero')
        self.ano_input = self.criar_campo_texto('Ano de lançamento', True)
        
        # Botões
        botoes = GridLayout(cols=2, spacing=dp(10), size_hint_y=None, height=dp(50))
        botoes.add_widget(self.criar_botao('Salvar', self.salvar_filme, COR_BOTAO))
        botoes.add_widget(self.criar_botao('Ver Lista', self.ir_para_lista, COR_BOTAO_SECUNDARIO))
        self.layout.add_widget(botoes)
    
    def criar_campo_texto(self, hint_text, apenas_numeros=False):
        """Cria um campo de texto padronizado"""
        campo = TextInput(
            hint_text=hint_text, multiline=False, size_hint_y=None, height=dp(40),
            background_color=(1, 1, 1, 0.9), foreground_color=(0, 0, 0, 1)
        )
        if apenas_numeros:
            campo.input_filter = 'int'
        self.layout.add_widget(campo)
        return campo
    
    def criar_botao(self, texto, callback, cor):
        """Cria um botão padronizado"""
        btn = Button(text=texto, background_color=cor, color=COR_TEXTO, bold=True)
        btn.bind(on_press=callback)
        return btn
    
    def salvar_filme(self, instance):
        """Salva um novo filme no banco de dados"""
        titulo = self.titulo_input.text.strip()
        genero = self.genero_input.text.strip()
        ano = self.ano_input.text.strip()
        
        if not all([titulo, genero, ano]):
            self.criar_popup('Erro', 'Preencha todos os campos!')
            return
        
        try:
            ano = int(ano)
            if not 1888 <= ano <= 2030:
                self.criar_popup('Erro', 'Ano deve ser entre 1888 e 2030!')
                return
            
            App.get_running_app().adicionar_filme(titulo, genero, ano)
            
            # Limpa os campos
            self.titulo_input.text = self.genero_input.text = self.ano_input.text = ''
            self.criar_popup('Sucesso', 'Filme cadastrado com sucesso!')
            
        except ValueError:
            self.criar_popup('Erro', 'Ano deve ser um número válido!')
    
    def ir_para_lista(self, instance):
        self.manager.current = 'lista'

class ListaScreen(TelaBase):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.construir_interface()
    
    def construir_interface(self):
        """Constrói a interface da tela de listagem"""
        # Título
        self.layout.add_widget(Label(
            text='Lista de Filmes', size_hint_y=None, height=dp(40),
            font_size='24sp', bold=True, color=COR_TEXTO
        ))
        
        # Barra de busca
        busca_layout = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(10))
        self.busca_input = TextInput(
            hint_text='Buscar por título...', size_hint_x=0.7,
            background_color=(1, 1, 1, 0.9), foreground_color=(0, 0, 0, 1)
        )
        busca_layout.add_widget(self.busca_input)
        busca_layout.add_widget(self.criar_botao('Buscar', self.buscar_filmes, COR_BOTAO))
        busca_layout.add_widget(self.criar_botao('Limpar', self.limpar_busca, COR_BOTAO_SECUNDARIO))
        self.layout.add_widget(busca_layout)
        
        # Lista de filmes
        self.scroll = ScrollView()
        self.lista_layout = GridLayout(cols=1, spacing=dp(10), size_hint_y=None)
        self.lista_layout.bind(minimum_height=self.lista_layout.setter('height'))
        self.scroll.add_widget(self.lista_layout)
        self.layout.add_widget(self.scroll)
        
        # Botão voltar
        self.layout.add_widget(self.criar_botao('Voltar ao Cadastro', self.ir_para_cadastro, COR_BOTAO_SECUNDARIO))
    
    def criar_botao(self, texto, callback, cor):
        """Cria um botão pequeno para a barra de busca"""
        btn = Button(text=texto, size_hint_x=0.15, background_color=cor, color=COR_TEXTO)
        btn.bind(on_press=callback)
        return btn
    
    def on_enter(self):
        self.carregar_filmes()
    
    def carregar_filmes(self, busca=None):
        """Carrega a lista de filmes"""
        self.lista_layout.clear_widgets()
        filmes = App.get_running_app().listar_filmes(busca)
        
        if not filmes:
            texto = 'Nenhum filme encontrado.' if busca else 'Nenhum filme cadastrado.'
            self.lista_layout.add_widget(Label(text=texto, size_hint_y=None, height=dp(40), color=COR_TEXTO))
            return
        
        for filme in filmes:
            item = BoxLayout(size_hint_y=None, height=dp(60), spacing=dp(5))
            
            info = Label(
                text=f'{filme[1]} ({filme[3]}) - {filme[2]}', size_hint_x=0.7,
                text_size=(None, None), halign='left', valign='middle', color=COR_TEXTO
            )
            
            item.add_widget(info)
            item.add_widget(self.criar_botao_item('Editar', lambda x, f=filme: self.editar_filme(f), COR_BOTAO))
            item.add_widget(self.criar_botao_item('Excluir', lambda x, f=filme: self.excluir_filme(f), COR_BOTAO_SECUNDARIO))
            
            self.lista_layout.add_widget(item)
    
    def criar_botao_item(self, texto, callback, cor):
        """Cria botão para os itens da lista"""
        btn = Button(text=texto, size_hint_x=0.15, background_color=cor, color=COR_TEXTO)
        btn.bind(on_press=callback)
        return btn
    
    def buscar_filmes(self, instance):
        busca = self.busca_input.text.strip()
        self.carregar_filmes(busca if busca else None)
    
    def limpar_busca(self, instance):
        self.busca_input.text = ''
        self.carregar_filmes()
    
    def editar_filme(self, filme):
        self.manager.get_screen('edicao').carregar_filme(filme)
        self.manager.current = 'edicao'
    
    def excluir_filme(self, filme):
        content = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10))
        content.add_widget(Label(text=f'Deseja excluir "{filme[1]}"?', color=(0, 0, 0, 1)))
        
        botoes = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(5))
        botoes.add_widget(self.criar_botao('Sim', lambda x: self.confirmar_exclusao(filme), COR_BOTAO))
        botoes.add_widget(self.criar_botao('Não', lambda x: x, COR_BOTAO_SECUNDARIO))
        
        content.add_widget(botoes)
        
        popup = Popup(title='Confirmar Exclusão', content=content, size_hint=(0.7, 0.3), background_color=COR_FUNDO)
        for btn in botoes.children:
            btn.bind(on_press=popup.dismiss)
        popup.open()
    
    def confirmar_exclusao(self, filme):
        App.get_running_app().deletar_filme(filme[0])
        self.carregar_filmes()
    
    def ir_para_cadastro(self, instance):
        self.manager.current = 'cadastro'

class EdicaoScreen(TelaBase):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.filme_id = None
        self.construir_interface()
    
    def construir_interface(self):
        """Constrói a interface da tela de edição"""
        # Título
        self.layout.add_widget(Label(
            text='Editar Filme', size_hint_y=None, height=dp(40),
            font_size='24sp', bold=True, color=COR_TEXTO
        ))
        
        # Campos de entrada
        self.titulo_input = self.criar_campo_texto('Título do filme')
        self.genero_input = self.criar_campo_texto('Gênero')
        self.ano_input = self.criar_campo_texto('Ano de lançamento', True)
        
        # Botões
        botoes = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(10))
        botoes.add_widget(self.criar_botao('Salvar Alterações', self.salvar_alteracoes, COR_BOTAO))
        botoes.add_widget(self.criar_botao('Cancelar', self.ir_para_lista, COR_BOTAO_SECUNDARIO))
        self.layout.add_widget(botoes)
    
    def criar_campo_texto(self, hint_text, apenas_numeros=False):
        """Cria um campo de texto padronizado"""
        campo = TextInput(
            hint_text=hint_text, multiline=False, size_hint_y=None, height=dp(40),
            background_color=(1, 1, 1, 1), foreground_color=(0, 0, 0, 1)
        )
        if apenas_numeros:
            campo.input_filter = 'int'
        self.layout.add_widget(campo)
        return campo
    
    def criar_botao(self, texto, callback, cor):
        """Cria um botão padronizado"""
        btn = Button(text=texto, background_color=cor, color=COR_TEXTO, bold=True)
        btn.bind(on_press=callback)
        return btn
    
    def carregar_filme(self, filme):
        self.filme_id = filme[0]
        self.titulo_input.text = filme[1]
        self.genero_input.text = filme[2]
        self.ano_input.text = str(filme[3])
    
    def salvar_alteracoes(self, instance):
        titulo = self.titulo_input.text.strip()
        genero = self.genero_input.text.strip()
        ano = self.ano_input.text.strip()
        
        if not all([titulo, genero, ano]):
            self.criar_popup('Erro', 'Preencha todos os campos!')
            return
        
        try:
            ano = int(ano)
            if not 1888 <= ano <= 2030:
                self.criar_popup('Erro', 'Ano deve ser entre 1888 e 2030!')
                return
            
            App.get_running_app().editar_filme(self.filme_id, titulo, genero, ano)
            self.criar_popup('Sucesso', 'Filme atualizado com sucesso!')
            self.ir_para_lista(None)
            
        except ValueError:
            self.criar_popup('Erro', 'Ano deve ser um número válido!')
    
    def ir_para_lista(self, instance):
        self.manager.current = 'lista'

class GerenciadorTelas(ScreenManager):
    pass

class SistemaFilmesApp(App):
    def build(self):
        self.criar_banco_dados()
        gerenciador = GerenciadorTelas()
        gerenciador.add_widget(CadastroScreen(name='cadastro'))
        gerenciador.add_widget(ListaScreen(name='lista'))
        gerenciador.add_widget(EdicaoScreen(name='edicao'))
        return gerenciador
    
    def criar_banco_dados(self):
        self.conn = sqlite3.connect('filmes.db')
        self.cursor = self.conn.cursor()
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS filmes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                titulo TEXT NOT NULL,
                genero TEXT NOT NULL,
                ano INTEGER NOT NULL
            )
        ''')
        self.conn.commit()
    
    def adicionar_filme(self, titulo, genero, ano):
        self.cursor.execute('INSERT INTO filmes (titulo, genero, ano) VALUES (?, ?, ?)', (titulo, genero, ano))
        self.conn.commit()
    
    def listar_filmes(self, busca=None):
        if busca:
            self.cursor.execute('SELECT * FROM filmes WHERE titulo LIKE ? ORDER BY titulo', (f'%{busca}%',))
        else:
            self.cursor.execute('SELECT * FROM filmes ORDER BY titulo')
        return self.cursor.fetchall()
    
    def editar_filme(self, filme_id, titulo, genero, ano):
        self.cursor.execute('UPDATE filmes SET titulo=?, genero=?, ano=? WHERE id=?', (titulo, genero, ano, filme_id))
        self.conn.commit()
    
    def deletar_filme(self, filme_id):
        self.cursor.execute('DELETE FROM filmes WHERE id=?', (filme_id,))
        self.conn.commit()
    
    def on_stop(self):
        self.conn.close()

if __name__ == '__main__':
    SistemaFilmesApp().run()