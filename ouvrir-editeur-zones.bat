@echo off
rem Ouvre l'editeur de zones (plan-masse/zones.html) dans le navigateur.
rem Il demarre le petit serveur local du projet : c'est lui qui permet au bouton
rem "Enregistrer" d'ecrire directement plan-masse/zones.json.
rem Laisser cette fenetre ouverte pendant le travail ; la fermer pour arreter.
cd /d "%~dp0"
start "" "http://localhost:8765/plan-masse/zones.html"
py plan-masse\outils\serveur_local.py 8765
