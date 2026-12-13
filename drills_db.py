"""Base de datos de ejercicios de básquetbol y motor de armado de entrenamientos."""

from __future__ import annotations

import random
from typing import Any

CATEGORIES: dict[str, dict[str, Any]] = {
    "Pre-Mini / U11 (6-11 años)": {
        "code": "U11",
        "min_age": 6,
        "max_age": 11,
        "focus": "Juego lúdico, coordinación motriz, control básico del balón y toma de decisiones simple.",
        "tips": "Mantené series cortas, divertidas y con mucho contacto con el balón. Priorizá la postura y mirar hacia adelante.",
    },
    "U13 (12-13 años)": {
        "code": "U13",
        "min_age": 12,
        "max_age": 13,
        "focus": "Fundamentos en velocidad, mecánica limpia de tiro y pase, lectura básica 1v1.",
        "tips": "Buscá ejecutar los fundamentos en movimiento real de juego, usando ambas manos por igual.",
    },
    "U15 (14-15 años)": {
        "code": "U15",
        "min_age": 14,
        "max_age": 15,
        "focus": "Cambios de ritmo, desequilibrio, finalizaciones variadas y tiro tras salida o recepción.",
        "tips": "Exigí intensidad de partido en cada repetición y lectura del defensor imaginario o real.",
    },
    "U17 (16-17 años)": {
        "code": "U17",
        "min_age": 16,
        "max_age": 17,
        "focus": "Detalles técnicos avanzados, ventaja en 1v1, tiro bajo fatiga y finalizaciones con contacto.",
        "tips": "Trabajá al 100% de velocidad de juego, cuidando los ángulos de ataque y el balance corporal.",
    },
    "Mayores (18+ años)": {
        "code": "Mayores",
        "min_age": 18,
        "max_age": 99,
        "focus": "Eficiencia táctica individual, lectura de ayudas, recursos de élite y consistencia.",
        "tips": "Simulá situaciones reales de partido (reloj, fatiga, marcadores) para transferir al 5v5.",
    },
}

FUNDAMENTALS: list[str] = [
    "Bote y Manejo de Balón",
    "Tiro y Mecánica",
    "Finalizaciones y Bandejas",
    "Pase y Recepción",
    "Defensa y Desplazamientos",
    "1v1 y Toma de Decisiones",
]

BLOCKS_ORDER: list[tuple[str, float, str]] = [
    ("Entrada en Calor", 0.18, "Activación neuromuscular, movilidad y dominio inicial."),
    ("Técnica Base", 0.30, "Construcción mecánica y control del fundamento."),
    ("Transferencia y Velocidad", 0.32, "Aplicación en movimiento real y cambios de ritmo."),
    ("Desafío / Juego Aplicado", 0.20, "Competencia con objetivo medible y vuelta a la calma."),
]

DRILLS: list[dict[str, Any]] = [
    # --- ENTRADA EN CALOR ---
    {
        "id": "warm_01",
        "name": "Despertar con balón (Slaps, vueltas y figuras en 8)",
        "block": "Entrada en Calor",
        "fundamentals": ["Bote y Manejo de Balón", "Pase y Recepción", "Finalizaciones y Bandejas"],
        "categories": ["U11", "U13", "U15", "U17", "Mayores"],
        "levels": ["Inicial", "Intermedio", "Avanzado"],
        "equipment": ["Solo balón"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 8,
        "reps": "30 seg por ejercicio x 2 rondas",
        "description": "Golpes suaves al balón con yemas, giros alrededor de cabeza, cintura y rodillas, y ochos entre las piernas sin mirar el balón.",
        "coaching_points": "Espalda recta, vista al frente y yemas activas (no palmas). Aumentar velocidad progresivamente.",
        "progression": "Realizarlo con ojos cerrados o haciendo tapping con los pies al mismo tiempo.",
    },
    {
        "id": "warm_02",
        "name": "Bote estacionario en V y cambios bajos",
        "block": "Entrada en Calor",
        "fundamentals": ["Bote y Manejo de Balón", "1v1 y Toma de Decisiones"],
        "categories": ["U11", "U13", "U15", "U17", "Mayores"],
        "levels": ["Inicial", "Intermedio", "Avanzado"],
        "equipment": ["Solo balón"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 10,
        "reps": "4 series de 45 seg (20 seg pausa)",
        "description": "En postura atlética baja, alternar bote en V frontal, lateral con cada mano y cambios bajos por delante debajo de las rodillas.",
        "coaching_points": "Cadera baja, mano libre protegiendo el balón y bote firme contra el piso.",
        "progression": "Agregar un aplauso entre botes o responder a señas visuales.",
    },
    {
        "id": "warm_03",
        "name": "Movilidad de tiro a un brazo (Form Shooting cercano)",
        "block": "Entrada en Calor",
        "fundamentals": ["Tiro y Mecánica"],
        "categories": ["U11", "U13", "U15", "U17", "Mayores"],
        "levels": ["Inicial", "Intermedio", "Avanzado"],
        "equipment": ["Aro"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 10,
        "reps": "30 conversiones limpias (10 frente, 10 der, 10 izq)",
        "description": "A 1 metro del aro, lanzar usando solo la mano hábil buscando parábola alta y muñequeo completo hasta que el balón caiga limpio.",
        "coaching_points": "Codo alineado al aro, extensión total de piernas y muñeca relajada (dedos apuntando al suelo al finalizar).",
        "progression": "Dar un paso atrás cada 5 conversiones seguidas sin tocar el aro.",
    },
    {
        "id": "warm_04",
        "name": "Desplazamientos defensivos en zigzag y caídas",
        "block": "Entrada en Calor",
        "fundamentals": ["Defensa y Desplazamientos"],
        "categories": ["U11", "U13", "U15", "U17", "Mayores"],
        "levels": ["Inicial", "Intermedio", "Avanzado"],
        "equipment": ["Solo balón", "Conos"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 10,
        "reps": "4 pasadas de media cancha (30 seg pausa)",
        "description": "Deslizamiento lateral en postura defensiva sin cruzar los pies, realizando drop-step (pivote de apertura) en cada cono o línea.",
        "coaching_points": "Centro de gravedad bajo, no juntar los talones y mantener manos activas en línea de pase o tiro.",
        "progression": "Sumar sprint de recuperación en el último tramo hasta la línea de fondo.",
    },
    {
        "id": "warm_05",
        "name": "Mikan Drill clásico y reverso",
        "block": "Entrada en Calor",
        "fundamentals": ["Finalizaciones y Bandejas"],
        "categories": ["U11", "U13", "U15", "U17", "Mayores"],
        "levels": ["Inicial", "Intermedio", "Avanzado"],
        "equipment": ["Aro"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 8,
        "reps": "3 series de 45 seg continuos",
        "description": "Debajo del aro, definir alternando mano derecha e izquierda usando el tablero, manteniendo el balón arriba sin bajarlo de los hombros.",
        "coaching_points": "Saltar con el pie contrario a la mano que lanza, vista fija en el cuadrado del tablero.",
        "progression": "Mikan inverso (de espaldas al aro) o con toque rápido sin que el balón toque el suelo.",
    },
    {
        "id": "warm_06",
        "name": "Juego del Semáforo con bote",
        "block": "Entrada en Calor",
        "fundamentals": ["Bote y Manejo de Balón", "1v1 y Toma de Decisiones"],
        "categories": ["U11", "U13"],
        "levels": ["Inicial", "Intermedio"],
        "equipment": ["Solo balón"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 10,
        "reps": "4 bloques de 1 minuto",
        "description": "Botar desplazándose por la cancha; a la señal (propia o de un compañero), Verde = sprint, Amarillo = bote de protección lento, Rojo = parada en 1 tiempo.",
        "coaching_points": "Mirada siempre arriba, frenar con equilibrio sin caminar ni perder el bote.",
        "progression": "Incluir cambio de dirección obligatorio cada vez que se dice Amarillo.",
    },

    # --- TÉCNICA BASE: BOTE Y MANEJO ---
    {
        "id": "drib_01",
        "name": "Cambios de dirección estáticos (Cross, Entre Piernas, Espalda)",
        "block": "Técnica Base",
        "fundamentals": ["Bote y Manejo de Balón"],
        "categories": ["U11", "U13", "U15", "U17", "Mayores"],
        "levels": ["Inicial", "Intermedio", "Avanzado"],
        "equipment": ["Solo balón"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 15,
        "reps": "4 series de 12 repeticiones por lado",
        "description": "Ejecutar bote de ataque y encadenar cambio por delante, entre piernas y por detrás de la espalda manteniendo ritmo explosivo.",
        "coaching_points": "Mover los pies junto con el balón (split step), bajar el centro de gravedad en cada cambio.",
        "progression": "Combinar dos cambios seguidos (ej. entre piernas + espalda) sin bote intermedio.",
    },
    {
        "id": "drib_02",
        "name": "Bote con pelota de tenis / sobrecarga cognitiva",
        "block": "Técnica Base",
        "fundamentals": ["Bote y Manejo de Balón"],
        "categories": ["U13", "U15", "U17", "Mayores"],
        "levels": ["Intermedio", "Avanzado"],
        "equipment": ["Pelota de tenis"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 14,
        "reps": "4 series de 45 seg por mano",
        "description": "Botar el balón de básquet con una mano mientras con la otra se lanza y atrapa una pelota de tenis tras realizar un cambio de mano.",
        "coaching_points": "Mantener la vista en la pelota de tenis, nunca mirar el balón de básquet.",
        "progression": "Hacerlo caminando o trotando entre conos.",
    },
    {
        "id": "drib_03",
        "name": "Pound Dribble + In & Out con lectura",
        "block": "Técnica Base",
        "fundamentals": ["Bote y Manejo de Balón", "1v1 y Toma de Decisiones"],
        "categories": ["U13", "U15", "U17", "Mayores"],
        "levels": ["Inicial", "Intermedio", "Avanzado"],
        "equipment": ["Solo balón", "Conos"],
        "mode": ["Solo"],
        "base_minutes": 14,
        "reps": "3 series de 10 ataques por perfil",
        "description": "Dos botes fuertes en el lugar (pound) seguidos de un amague In & Out (finta de hombro y cadera) para atacar el cono lateral.",
        "coaching_points": "Vender la finta con los ojos y el hombro; la mano no pasa por debajo del balón.",
        "progression": "Si el cono simboliza ayuda defensiva, responder con crossover explosivo.",
    },

    # --- TÉCNICA BASE: TIRO Y MECÁNICA ---
    {
        "id": "shoot_01",
        "name": "Mecánica completa: 1-2 pasos y Catch & Shoot cercano",
        "block": "Técnica Base",
        "fundamentals": ["Tiro y Mecánica"],
        "categories": ["U11", "U13", "U15", "U17", "Mayores"],
        "levels": ["Inicial", "Intermedio", "Avanzado"],
        "equipment": ["Aro"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 15,
        "reps": "5 series de 10 tiros desde 5 ángulos (media distancia)",
        "description": "Autopase con retroceso (o pase de compañero), recepción en flexión (pies ya preparados) y lanzamiento fluido en un solo tiempo.",
        "coaching_points": "Atraparla con la cadera baja, subir balón y piernas sincronizados, sostener el seguimiento.",
        "progression": "Alternar recepción con parada en 1 tiempo y parada en 2 tiempos (pie interno-externo).",
    },
    {
        "id": "shoot_02",
        "name": "Tiro tras 1 bote (Pull-up Jumper)",
        "block": "Técnica Base",
        "fundamentals": ["Tiro y Mecánica", "1v1 y Toma de Decisiones"],
        "categories": ["U13", "U15", "U17", "Mayores"],
        "levels": ["Intermedio", "Avanzado"],
        "equipment": ["Aro", "Conos"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 15,
        "reps": "4 series de 8 tiros por perfil (derecha e izquierda)",
        "description": "Desde la línea de 3 puntos, finta de tiro o salida abierta, 1 bote largo y frenado seco en equilibrio vertical para lanzar.",
        "coaching_points": "No irse hacia adelante en el salto; frenar fuerte con el pie de ataque y subir recto.",
        "progression": "Incorporar paso atrás (Step-back) tras el bote.",
    },
    {
        "id": "shoot_03",
        "name": "Tiros libres con rutina y respiración",
        "block": "Técnica Base",
        "fundamentals": ["Tiro y Mecánica"],
        "categories": ["U11", "U13", "U15", "U17", "Mayores"],
        "levels": ["Inicial", "Intermedio", "Avanzado"],
        "equipment": ["Aro"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 10,
        "reps": "4 tandas de 5 tiros libres (20 total)",
        "description": "Definir una rutina fija (ej. 2 botes, respiración profunda, vista al aro) y ejecutarla idéntica en cada lanzamiento.",
        "coaching_points": "Ritmo constante, flexión de rodillas y arco pronunciado.",
        "progression": "Realizar 2 sprints cortos antes de cada tanda para tirar con pulsaciones altas.",
    },

    # --- TÉCNICA BASE: FINALIZACIONES ---
    {
        "id": "fin_01",
        "name": "Bandeja clásica y bandeja a pie cambiado (Wrong-Foot)",
        "block": "Técnica Base",
        "fundamentals": ["Finalizaciones y Bandejas"],
        "categories": ["U11", "U13", "U15", "U17", "Mayores"],
        "levels": ["Inicial", "Intermedio", "Avanzado"],
        "equipment": ["Aro", "Conos"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 15,
        "reps": "3 series de 8 bandeja por cada lado y variante",
        "description": "Atacar desde 45° alternando bandeja tradicional (2 pasos) y bandeja a pie cambiado (1 paso sorpresa) para alterar el timing del taponador.",
        "coaching_points": "Proteger el balón pegado al cuerpo o arriba en la subida; soltar suave contra el tablero.",
        "progression": "En U15+, finalizar con mano externa o bandeja pasada (reverse) por detrás del aro.",
    },
    {
        "id": "fin_02",
        "name": "Eurostep y Floater (Bomba) frente a ayuda",
        "block": "Técnica Base",
        "fundamentals": ["Finalizaciones y Bandejas", "1v1 y Toma de Decisiones"],
        "categories": ["U15", "U17", "Mayores"],
        "levels": ["Intermedio", "Avanzado"],
        "equipment": ["Aro", "Conos"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 16,
        "reps": "4 series de 6 repeticiones por perfil",
        "description": "Colocar un cono o silla en la línea de carga. Atacar en velocidad y resolver con Eurostep (paso lateral amplio) o Floater antes de llegar al cono.",
        "coaching_points": "En el Eurostep, recoger el balón firme con dos manos y cambiar de carril en el primer paso. En el floater, saltar hacia arriba y no hacia el defensor.",
        "progression": "Un compañero muestra una señal (mano arriba = floater, quieto = Eurostep).",
    },
    {
        "id": "fin_03",
        "name": "Finalizaciones con paso cero y parada en 2 tiempos (Power Layup)",
        "block": "Técnica Base",
        "fundamentals": ["Finalizaciones y Bandejas"],
        "categories": ["U13", "U15", "U17", "Mayores"],
        "levels": ["Inicial", "Intermedio", "Avanzado"],
        "equipment": ["Aro"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 14,
        "reps": "3 series de 10 finalizaciones",
        "description": "Penetrar al corazón de la pintura, caer firme en dos pies (jump stop), finta de tiro (up-and-under o amague) y definir con fuerza.",
        "coaching_points": "Caer equilibrado y ancho para resistir contacto; no apurar la definición tras la finta.",
        "progression": "Agregar un compañero con almohadilla o contacto suave en el hombro.",
    },

    # --- TÉCNICA BASE: PASE Y RECEPCIÓN ---
    {
        "id": "pass_01",
        "name": "Pases contra pared (Pecho, Picado, Sobre cabeza y Una mano)",
        "block": "Técnica Base",
        "fundamentals": ["Pase y Recepción"],
        "categories": ["U11", "U13", "U15", "U17", "Mayores"],
        "levels": ["Inicial", "Intermedio", "Avanzado"],
        "equipment": ["Solo balón"],
        "mode": ["Solo"],
        "base_minutes": 14,
        "reps": "4 series de 20 pases por tipo",
        "description": "A 3 metros de una pared, marcar un blanco y ejecutar pases tensos de pecho, picado y a una mano (push pass) tras bote previo.",
        "coaching_points": "Dar un paso hacia el objetivo, extender codos y girar pulgares hacia abajo. Recibir absorbiendo el balón con dos manos.",
        "progression": "Ejecutar el pase a una mano directamente desde el bote vivo sin agarrar el balón con la otra mano.",
    },
    {
        "id": "pass_02",
        "name": "Pases en movimiento y lectura de ángulo (Con compañero)",
        "block": "Técnica Base",
        "fundamentals": ["Pase y Recepción", "1v1 y Toma de Decisiones"],
        "categories": ["U11", "U13", "U15", "U17", "Mayores"],
        "levels": ["Inicial", "Intermedio", "Avanzado"],
        "equipment": ["Solo balón"],
        "mode": ["Con compañero"],
        "base_minutes": 15,
        "reps": "4 bloques de 2 minutos",
        "description": "Avanzar por la cancha pasándose el balón sin que caiga al piso, alternando pase de pecho, picado y adelantado al espacio.",
        "coaching_points": "Pasar al pecho o a la mano alejada del defensor; quien recibe debe mostrar blanco con sus manos.",
        "progression": "Agregar un pase extra tras finta de tiro o pase de faja/gancho en carrera.",
    },

    # --- TÉCNICA BASE: DEFENSA ---
    {
        "id": "def_01",
        "name": "Triángulo defensivo: Close-out y contención",
        "block": "Técnica Base",
        "fundamentals": ["Defensa y Desplazamientos"],
        "categories": ["U13", "U15", "U17", "Mayores"],
        "levels": ["Inicial", "Intermedio", "Avanzado"],
        "equipment": ["Conos"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 15,
        "reps": "4 series de 6 repeticiones por lado",
        "description": "Sprintar desde pintura hacia el perímetro (close-out), frenar con pasos cortos (choppies) y mano arriba, y deslizar 3 pasos laterales conteniendo la penetración.",
        "coaching_points": "Velocidad en el 70% inicial, control y centro de gravedad bajo en el 30% final para no ser superado en 1v1.",
        "progression": "Un compañero en el perímetro decide al instante si tira o penetra para obligar a reaccionar.",
    },
    {
        "id": "def_02",
        "name": "Espejo defensivo 1v1 en carril (Sin balón o con balón)",
        "block": "Técnica Base",
        "fundamentals": ["Defensa y Desplazamientos", "1v1 y Toma de Decisiones"],
        "categories": ["U11", "U13", "U15", "U17", "Mayores"],
        "levels": ["Inicial", "Intermedio", "Avanzado"],
        "equipment": ["Solo balón", "Conos"],
        "mode": ["Con compañero"],
        "base_minutes": 14,
        "reps": "6 duelos de 15 segundos (30 seg pausa)",
        "description": "En un pasillo de 4 metros delimitado por conos, el atacante cambia de dirección lateralmente y el defensor debe mantenerse siempre frente a su pecho.",
        "coaching_points": "Mirar la cadera/ombligo del atacante (no sus fintas de cabeza). Mantener manos anchas.",
        "progression": "Habilitar al atacante para botar e intentar cruzar la línea final.",
    },

    # --- TRANSFERENCIA Y VELOCIDAD ---
    {
        "id": "trans_01",
        "name": "Ataque a conos en circuito (Bote + Finalización)",
        "block": "Transferencia y Velocidad",
        "fundamentals": ["Bote y Manejo de Balón", "Finalizaciones y Bandejas"],
        "categories": ["U11", "U13", "U15", "U17", "Mayores"],
        "levels": ["Inicial", "Intermedio", "Avanzado"],
        "equipment": ["Aro", "Conos"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 16,
        "reps": "4 series de 6 pasadas completas",
        "description": "Salir desde mitad de cancha a máxima velocidad, superar 2 conos con cambios de mano predefinidos y atacar el aro con bandeja o tiro corto.",
        "coaching_points": "Cambiar de ritmo después de cada cono: lento para engañar, explosivo para atacar.",
        "progression": "Definir el último ataque según una regla: si el balón entra limpio, vale doble.",
    },
    {
        "id": "trans_02",
        "name": "Tiro en movimiento tras cortina simulada (Curl / Flare / Fade)",
        "block": "Transferencia y Velocidad",
        "fundamentals": ["Tiro y Mecánica"],
        "categories": ["U15", "U17", "Mayores"],
        "levels": ["Intermedio", "Avanzado"],
        "equipment": ["Aro", "Conos"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 16,
        "reps": "3 series de 9 tiros (3 por lectura)",
        "description": "Partir desde esquina o bajo aro, rodear un cono a velocidad de juego, recibir autopase o pase de compañero y lanzar en equilibrio.",
        "coaching_points": "Alinear hombros y pies hacia el aro antes de que llegue el balón (footwork previo).",
        "progression": "Agregar finta de tiro + 1 bote lateral antes de lanzar.",
    },
    {
        "id": "trans_03",
        "name": "Triple Amenaza + Salida Cruzada o Abierta al 1v1",
        "block": "Transferencia y Velocidad",
        "fundamentals": ["1v1 y Toma de Decisiones", "Bote y Manejo de Balón", "Tiro y Mecánica"],
        "categories": ["U13", "U15", "U17", "Mayores"],
        "levels": ["Inicial", "Intermedio", "Avanzado"],
        "equipment": ["Aro"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 15,
        "reps": "4 series de 8 ataques (4 por lado)",
        "description": "Recibir en el perímetro en postura de triple amenaza, leer el pie adelantado del defensor (o cono) y atacar con salida directa o cruzada.",
        "coaching_points": "Proteger el balón en el bolsillo lateral, primer paso largo superando la cadera del defensor y balón adelante.",
        "progression": "Limitar a máximo 2 botes para resolver.",
    },
    {
        "id": "trans_04",
        "name": "Transición defensiva + Balance y recuperación",
        "block": "Transferencia y Velocidad",
        "fundamentals": ["Defensa y Desplazamientos"],
        "categories": ["U13", "U15", "U17", "Mayores"],
        "levels": ["Intermedio", "Avanzado"],
        "equipment": ["Aro"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 15,
        "reps": "6 repeticiones intensas con 45 seg pausa",
        "description": "Tocar línea de fondo ofensiva, sprintar hacia atrás hasta línea de tiros libres defendiendo la pintura y hacer close-out hacia la esquina.",
        "coaching_points": "Correr mirando el balón por encima del hombro, frenar en zona de ayuda y luego salir al tirador.",
        "progression": "Con compañero: el atacante lanza un pase largo y juega 1v1 real tras el close-out.",
    },
    {
        "id": "trans_05",
        "name": "Pase y corte (Give & Go) con definición",
        "block": "Transferencia y Velocidad",
        "fundamentals": ["Pase y Recepción", "Finalizaciones y Bandejas"],
        "categories": ["U11", "U13", "U15", "U17", "Mayores"],
        "levels": ["Inicial", "Intermedio", "Avanzado"],
        "equipment": ["Aro"],
        "mode": ["Con compañero"],
        "base_minutes": 15,
        "reps": "3 series de 10 conversiones",
        "description": "Pasar al compañero en el alero, fintar hacia afuera y cortar explosivo hacia el aro para recibir el pase picado y definir.",
        "coaching_points": "Cambio de ritmo en el corte y mano objetivo pidiendo el balón lejos del defensor.",
        "progression": "Si el compañero niega el pase, abrirse para recibir en el perímetro y tirar.",
    },
    {
        "id": "trans_06",
        "name": "1v1 con ventaja desde la espalda o lateral",
        "block": "Transferencia y Velocidad",
        "fundamentals": ["1v1 y Toma de Decisiones", "Finalizaciones y Bandejas", "Defensa y Desplazamientos"],
        "categories": ["U13", "U15", "U17", "Mayores"],
        "levels": ["Intermedio", "Avanzado"],
        "equipment": ["Aro"],
        "mode": ["Con compañero"],
        "base_minutes": 16,
        "reps": "8 posesiones cada uno",
        "description": "El defensor comienza tocando un cono o detrás del atacante; ante el primer bote, intenta recuperar mientras el atacante resuelve rápido en máximo 3 botes.",
        "coaching_points": "Atacante: mantener al defensor en la espalda (jail dribble). Defensor: no hacer falta, puntear arriba.",
        "progression": "Reducir a máximo 2 botes.",
    },
    {
        "id": "trans_07",
        "name": "Circuito de manejo sin aro (Velocidad y frenos)",
        "block": "Transferencia y Velocidad",
        "fundamentals": ["Bote y Manejo de Balón", "Defensa y Desplazamientos"],
        "categories": ["U11", "U13", "U15", "U17", "Mayores"],
        "levels": ["Inicial", "Intermedio", "Avanzado"],
        "equipment": ["Solo balón", "Conos"],
        "mode": ["Solo"],
        "base_minutes": 15,
        "reps": "5 pasadas cronometradas (1 min pausa)",
        "description": "Trazar 4 conos en cuadrado. Sprint con bote al frente, retroceso defensivo con bote de protección, cambio entre piernas y sprint lateral.",
        "coaching_points": "Control total en los cambios de dirección sin perder la altura baja.",
        "progression": "Intentar bajar el tiempo propio en cada pasada sin cometer pérdidas.",
    },

    # --- DESAFÍO / JUEGO APLICADO ---
    {
        "id": "game_01",
        "name": "Reto de los 21 puntos / Racha de tiro",
        "block": "Desafío / Juego Aplicado",
        "fundamentals": ["Tiro y Mecánica", "Finalizaciones y Bandejas"],
        "categories": ["U11", "U13", "U15", "U17", "Mayores"],
        "levels": ["Inicial", "Intermedio", "Avanzado"],
        "equipment": ["Aro"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 12,
        "reps": "Hasta llegar a 21 puntos (o máximo 10 min)",
        "description": "Cada conversión limpia vale +2 pts, conversión con aro +1 pt, fallo -1 pt (en U11 no restar puntos). Exige máxima concentración al cierre.",
        "coaching_points": "Respirar antes de lanzar incluso cansado; mantener la mecánica exacta del inicio.",
        "progression": "En U15+, un fallo consecutivo reinicia el puntaje a la mitad.",
    },
    {
        "id": "game_02",
        "name": "1v1 King of the Court (Máximo 3 botes)",
        "block": "Desafío / Juego Aplicado",
        "fundamentals": ["1v1 y Toma de Decisiones", "Defensa y Desplazamientos", "Finalizaciones y Bandejas"],
        "categories": ["U13", "U15", "U17", "Mayores"],
        "levels": ["Inicial", "Intermedio", "Avanzado"],
        "equipment": ["Aro"],
        "mode": ["Con compañero"],
        "base_minutes": 12,
        "reps": "Al mejor de 7 puntos (gana por 2)",
        "description": "Partido 1v1 con límite estricto de 3 botes por posesión. Premia la toma de decisiones rápida y la defensa sin faltas.",
        "coaching_points": "Atacar espacios abiertos de inmediato; en defensa, obligar a tirar punteado.",
        "progression": "Bajar a 2 botes o iniciar desde distintas posiciones del campo.",
    },
    {
        "id": "game_03",
        "name": "Desafío de 60 segundos: Cambios y control",
        "block": "Desafío / Juego Aplicado",
        "fundamentals": ["Bote y Manejo de Balón", "Pase y Recepción", "Defensa y Desplazamientos"],
        "categories": ["U11", "U13", "U15", "U17", "Mayores"],
        "levels": ["Inicial", "Intermedio", "Avanzado"],
        "equipment": ["Solo balón"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 10,
        "reps": "3 intentos de 60 seg (superar récord personal)",
        "description": "Contar cuántos cambios limpios (crossover, entre piernas o pases contra pared) se logran en 60 segundos sin que se escape el balón.",
        "coaching_points": "Mantener postura baja y ritmo constante; si se escapa, recuperar rápido y seguir.",
        "progression": "Vendar la vista o alternar mano izquierda/derecha cada 10 repeticiones.",
    },
    {
        "id": "game_04",
        "name": "Vuelta a la calma: Tiros suaves + Elongación guiada",
        "block": "Desafío / Juego Aplicado",
        "fundamentals": ["Bote y Manejo de Balón", "Tiro y Mecánica", "Finalizaciones y Bandejas", "Pase y Recepción", "Defensa y Desplazamientos", "1v1 y Toma de Decisiones"],
        "categories": ["U11", "U13", "U15", "U17", "Mayores"],
        "levels": ["Inicial", "Intermedio", "Avanzado"],
        "equipment": ["Solo balón"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 6,
        "reps": "5 minutos de estiramiento estático",
        "description": "Caminar suave bajando pulsaciones y estirar gemelos, cuádriceps, isquiotibiales, cadera, hombros y antebrazos (20-30 seg por grupo).",
        "coaching_points": "Respiración nasal profunda, sin rebotes en los estiramientos.",
        "progression": "Anotar en el cuaderno o app qué salió mejor hoy y qué mejorar en la próxima sesión.",
    },
]


def map_age_to_category(age: int) -> str:
    """Devuelve la clave de categoría correspondiente a una edad dada."""
    for label, meta in CATEGORIES.items():
        if meta["min_age"] <= age <= meta["max_age"]:
            return label
    return "Mayores (18+ años)"


def filter_drills(
    category_label: str,
    fundamentals: list[str],
    level: str,
    mode: str,
    available_equipment: list[str],
    block: str | None = None,
) -> list[dict[str, Any]]:
    """Filtra ejercicios compatibles con los parámetros del jugador."""
    cat_code = CATEGORIES[category_label]["code"]
    results: list[dict[str, Any]] = []

    for drill in DRILLS:
        if block and drill["block"] != block:
            continue
        if cat_code not in drill["categories"]:
            continue
        if level not in drill["levels"]:
            continue
        if mode not in drill["mode"]:
            continue
        # El ejercicio es viable si al menos uno de sus requerimientos básicos está cubierto
        # o si solo requiere "Solo balón" (siempre disponible)
        req_eq = drill["equipment"]
        if not any(eq in available_equipment or eq == "Solo balón" for eq in req_eq):
            continue
        if fundamentals and not any(f in drill["fundamentals"] for f in fundamentals):
            continue
        results.append(drill)

    return results


def generate_workout(
    category_label: str,
    fundamentals: list[str],
    total_minutes: int,
    level: str,
    mode: str,
    available_equipment: list[str],
    seed: int | None = None,
) -> list[dict[str, Any]]:
    """Arma un entrenamiento completo dividido en 4 bloques proporcionales."""
    rng = random.Random(seed)
    cat_code = CATEGORIES[category_label]["code"]
    plan: list[dict[str, Any]] = []
    used_ids: set[str] = set()

    for block_name, ratio, block_goal in BLOCKS_ORDER:
        target_min = max(5, round(total_minutes * ratio))

        # 1. Búsqueda estricta por fundamento, categoría, nivel, modo y materiales
        candidates = [
            d
            for d in filter_drills(
                category_label, fundamentals, level, mode, available_equipment, block=block_name
            )
            if d["id"] not in used_ids
        ]

        # 2. Fallback sin restricción de nivel si faltan opciones
        if not candidates:
            candidates = [
                d
                for d in DRILLS
                if d["block"] == block_name
                and cat_code in d["categories"]
                and mode in d["mode"]
                and any(eq in available_equipment or eq == "Solo balón" for eq in d["equipment"])
                and (not fundamentals or any(f in d["fundamentals"] for f in fundamentals))
                and d["id"] not in used_ids
            ]

        # 3. Fallback general del bloque para esa categoría y material
        if not candidates:
            candidates = [
                d
                for d in DRILLS
                if d["block"] == block_name
                and cat_code in d["categories"]
                and any(eq in available_equipment or eq == "Solo balón" for eq in d["equipment"])
                and d["id"] not in used_ids
            ]

        if not candidates:
            continue

        # Elegir 1 o 2 ejercicios según duración del bloque
        chosen = rng.choice(candidates)
        used_ids.add(chosen["id"])

        drill_copy = dict(chosen)
        drill_copy["assigned_minutes"] = target_min
        drill_copy["block_goal"] = block_goal
        plan.append(drill_copy)

    # Ajustar minutos para que sumen exactamente total_minutes
    if plan:
        diff = total_minutes - sum(item["assigned_minutes"] for item in plan)
        plan[-1]["assigned_minutes"] = max(4, plan[-1]["assigned_minutes"] + diff)

    return plan
