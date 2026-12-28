### v1.0.2 (development)
- [ ] [Phase 5 monitoring](financial-deviation-monitoring.md) verified on synthetic bank data. Historical investment coverage, broader acceptance and rollout remain open.
- [x] [Phase 4 financial approval](financial-plan-approval.md) and [immutable baselines](financial-plan-baselines.md) implemented for synthetic verification. Production rollout pending.
- [x] [Phase 3 coordinated draft financial plans](financial-plans.md) verified with synthetic Delta and isolated Chromium. Production rollout and formal approval remain pending.
- [x] [Phase 1C simulations and financial references](financial-projection-configurations.md) verified in an isolated Chromium stack. Production rollout remains pending.
- [x] [Phase 2 resources and exploratory validation](financial-resource-model.md) and [contribution capacity](financial-contribution-capacity.md) implemented and tested with synthetic storage. No production migration.
- [x] [Financial goal projections, phases 1A and 1B](financial-goal-projections.md) implemented and tested with synthetic data. Live deployment and browser verification remain pending.
- DONE - incorporate more dockers and fix the issues to connect. I think we are obligating the environment variable to be setup. maybe we need to insert in .env, gitingore and put a message that needs to be setup the first time. maybe there are other options.
- DONE - mcp-server is not starting correctly and in the logs show that "requests" is not found. I need to debug because now it should be in the pyproject.toml and after doing task build does not show any error.
- DONE - start migrating audioserver so it can be run from tasks in ermes-stack
- DONE - hacer que task logs me permita filtrar por los logs de audioserver
- DONE - hacer que task status me permita ver tambien el audioserver. igual audioserver tendria que mostrarse en minusculas.
- DONE - testear task build con audioserver
- DONE - luego mirar el servicio de aina
- DONE - arrancar el servicio del modelo con llama-cpp
- DONE - tinc que determinar si el RouterAgent es realitat algo que es te que instanciar amb el orchestrator o es independent.
- DONE - falta acabar de arreglar el audioctl perque sigui mes robust. 
- DONE - tenemos un error en audioserver. no muestra suficientes logs y los logs que muestra no son buenos.
- DONE - el mcp falla perque no te els intents. haig de fer una mica solida aquesta situació: s'ha de fer un script de init? hauria de fallar el mcp sino te intents?
- DONE - mirar de generar logs al cli, perque no se si falla que pot ser i vull alguna forma facil de generarlos tipus "task". com que es un cli ho haig de pensar.
- DONE - despres d'aixo lo seu seria veure si puc fer sonar la veu de la resposta. ja funciona la veu. He trobat diversos problemes: la configuracio config.json no era la correcta. no hi habia una forma de comprobar-ho. el audioserver apuntaba a una ruta antiga i al recompilar hi havia 2 processos audioserver.
- DONE - intentar que el audioctl detecti si hi ha mes de un audioserver corrent com a process i escoltant al mateix port i m'avisi. no se si fer que mati l'antic process. potser es que no es el mateix arrancar un process desde de windows que des de linux.
- DONE - fer que el commandline retorni amb streaming i no fins que s'esperi la frase completa.
- DONE - pensar un sistema per actualitzar la vector database que tingui sentit. començar a fer-la servir per enrutar cap als correspondents agents.
- DONE - sembla que l'enrutat a un intent en concret no està funcionant. M'haig d'assegurar que enruta be i el intent funciona be. Començar per el de la hora.
- DONE - millorar el display de taules perque el header i la barra de moviment lateral no sempre hi siguin.
- DONE - fer que en el frontend no hi hagi aquest error que cada vegada va mes lent al escriure. arreglar.
- DONE - canviar una categoria en una sola instrucció.
- DONE - selecciona els assentaments contables que no tinguin cap categoria
- DONE - quan poses un missatge tarda a respondre
- DONE - "mostram els assentaments contables de la ultima selecció agrupats per categoria" no funciona molt be. Hauriem de enseñar els de un periode.
- DONE - crear la taula de bank_accounts.
- DONE - crear la taula de cuentas de inversion, similar a la de cuentas corrientes. entiendo tendria que incluir las de indexa capital y las de banc sabadell, santander, etc.
- DONE - permitir modificar las cuentas gestionadas de inversion. Cuando detecte la skill de modificación tendria que detectar cual es y luego exigir los campos obligatorios ofreciendo ayuda. Creo que podemos modificar "financial_entry_new_managed_investment_account.py" por algo como "financial_entry_managed_investment_accounts.py", asi podemos poner alli las inserciones y modificaciones de este tipo de cuentas. 
- DONE - crear la taula de financial_entities. permetre afegir dades per la pantalla. 
- DONE - finalize the ability to create financial budgets
- DONE - Add Docker preview and a GitHub Pages workflow for the Zensical portal.
- la piscina i la meva ortodòncia son despeses especials. no son inversions pero si que son una mena de "inversió de futur". En tot cas m'agradaria saber el que estalvio sense tenir en compte això perque es podria considerar que això ho pago amb estalvis que deixo de estalviar. M'interessa saber si apart de això continuo estalviant amb les despeses corrents. També vull saber com classificar-ho dins de les meves contes.
- implementar el anàlisi de "partides", perque m'agradaria saber quan porto gastat en regals de Nadal, per exemple.


- seleccionar diversos record_id's.

- Moure els scripts de intent clasification o al orchestrator o al stack. Crec que es millor moure-ho al stack.
- migrar el task devices al audioctl, i treure l'script de windows.


- migrar assistant. el orchestrator esta restarting. estic deprecant sounddevice library i he trobat que hi ha 3 possibles candidats a deprecar: recording.py
simulstreaming_whisper_server.py
whisper_streaming/whisper_server.py


Algunes frases:
- digues els assentaments contables
- canvia l'assentament 01a23536-549e-74fe-90e7-4cd8f8320711 a la categoria Traspas
- Mostra només els assentaments comptables amb operation_date a partir de l’1 d’octubre de 2026 i anterior a l’1 de novembre de 2026.
- Categoritza automàticament els assentaments comptables de l’última selecció.
- mostra els assentaments contables de la ultima selecció agrupats per categoria
- llista les contes de cartera gestionades que tinc

### Next phase - Collect project documentation for ermes-docs
- [ ] Inventory tracked Markdown and assets in each repository. Record source paths and revisions, and review content for public release.
- [ ] ermes-stack: collect setup, Compose, Milvus and WebSocket guides. Exclude internal project tracking.
- [ ] ermes-backend: collect API and configuration instructions from README.md.
- [ ] ermes-frontend: collect development and desktop setup from README.md.
- [ ] ermes-cli: collect installation and command examples from README.md.
- [ ] ermes-orchestrator: collect routing and service setup from README.md.
- [ ] ermes-mcp: collect server setup and tool documentation from README.md.
- [ ] ermes-agents: collect README.md and financial-agent category rules.
- [ ] ermes-llamacpp: collect model configuration from README.md.
- [ ] ermes-tts: review README.md and services/tts/*.md for voice setup.
- [ ] ermes-telemetry: author a README with setup and usage before importing it.
- [ ] ermes-docs: document contributor steps and automate repeatable imports into docs/<repository>/ with source attribution, relative links and assets.
- [ ] Check navigation, search, images and links in Docker and under /ermes-docs/ on Pages.
