"""Shared parameter values for Blender previews and Unreal material instances.
Tint is a linear multiplier. Span is in cm; only a surface class owns its UV scale.
"""
palette = {}


def mat(name, source, tint=(1.,1.,1.), roughness=0., metal=1., detail=.0, wear=.0, glow=0., shader='Metal', label=None):
    palette[name]=dict(source=source,tint=tint,roughness=roughness,metal=metal,
                       detail=detail,wear=wear,glow=glow,shader=shader,label=label or name)


mat('Wash','Wash',shader='Wash',detail=.56,wear=1.,label='Окрашенный бетон')
mat('Cast','Cast',shader='Cast',detail=.8,wear=.43,label='Старый бетон')
mat('Tile','Tile',shader='Tile',detail=.23,wear=.82,label='Метлахская плитка')
mat('Steel','Steel',detail=.29,wear=.67,label='Потёртая сталь')
mat('Nickel','Steel',(1.17,1.17,1.14),-.12,detail=.11,wear=.46,label='Полированная сталь')
mat('Iron','Steel',(.21,.24,.25),.067,.78,.42,.71,label='Чернёная сталь')
mat('Duct','Steel',(.56,.62,.64),.09,.82,.33,.49,label='Оцинкованный лист')
mat('Brass','Steel',(1.24,.69,.27),-.028,.98,.18,.31,label='Латунь')
mat('Coat','Coat',(.235,.32,.275),.014,detail=.25,wear=.87,label='Эмаль щитов')
mat('Moss','Coat',(.101,.196,.155),.053,detail=.42,wear=.94,label='Зелёная эмаль труб')
mat('Dark','Coat',(.066,.093,.095),.062,detail=.31,wear=.94,label='Тёмная эмаль рам')
mat('Red','Coat',(.567,.062,.035),-.021,detail=.29,wear=.88,label='Сурик')
mat('Ochre','Coat',(1.12,.538,.10),.045,detail=.34,wear=.97,label='Охра ограждений')
mat('Ivory','Coat',(1.12,1.04,.93),.036,detail=.27,wear=.48,label='Слоновая кость')
mat('Rubber','Rubber',shader='Polymer',detail=.39,label='Резина')
mat('Resin','Resin',shader='Polymer',detail=.13,label='Пластик')
mat('Black','Resin',(.046,.043,.039),-.054,detail=.08,shader='Polymer',label='Бакелит')
mat('Cord','Cord',(.61,.63,.63),shader='Polymer',detail=.15,label='Кабельная изоляция')
mat('Live','Cord',(4.36,.52,.35),shader='Polymer',detail=.11,label='Красная изоляция')
mat('Pane','Pane',shader='Glass',label='Стекло')
mat('Index','Index',shader='Print',label='Заводская маркировка')
for name,tint,strength,label in (
    ('Tube',(.69,.885,1.),31,'Дневная трубка'), ('Quiet',(.49,.59,.63),0,'Погашенная трубка'),
    ('Safety',(1.,.139,.026),22,'Аварийный плафон'), ('ColdRed',(.34,.028,.008),0,'Погашенный плафон'),
    ('Signal',(.116,1.,.46),7,'Индикатор'), ('Pilot',(1.,.407,.058),9,'Контрольная лампа')):
    mat(name,None,tint,glow=strength,shader='Light',label=label)
