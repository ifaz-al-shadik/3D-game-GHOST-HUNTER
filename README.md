Ghost Hunter 3D – Project Plan
1. Project Overview
•	Game Title: Ghost Hunter 3D
•	Genre: First-Person Survival / Action
•	Platform: PC (Windows, Linux, Mac) – extendable to WebGL / Mobile
•	Engine/Framework: Python with OpenGL
•	Core Loop:
1.	Explore random environments
2.	Collect Goggles to see invisible ghosts
3.	Shoot and kill ghosts → earn score
4.	After threshold kills → Boss spawns
5.	Defeat Boss → earn Annual Points and environment switches
6.	Repeat loop → increasing difficulty
________________________________________
2. Objectives
•	Build a replayable 3D game with progression through environments
•	Implement ghost invisibility mechanic with time-limited Goggles
•	Add boss fights that gate environment transitions
•	Keep gameplay scalable for future content 
________________________________________
3. Features Breakdown
3.1 Core Gameplay
•	Player
o	First-person movement
o	Shooting mechanic (projectiles/raycasting)
o	Health system
•	Ghosts
o	Random spawns around the environment
o	Invisibility after timer
o	Visible only with Goggles
o	Deal damage if too close
•	Boss
o	Appears after X ghost kills
o	Higher health, unique attacks (summons minions)
o	Drops Annual Points on death
o	Triggers environment switch
•	Environments (Randomly Switched)
1.	Haunted Castle Halls
2.	Abandoned City Streets
3.	Dark Forest
4.	Ancient Graveyard
•	Goggles (Pickups)
o	Spawn randomly in the environment
o	Collect to temporarily see invisible ghosts
o	Timer-limited effect
________________________________________
3.2 UI / HUD
•	Health bar
•	Score counter
•	Annual Points counter
•	Goggles timer indicator
•	Boss health bar
________________________________________
3.3 Audio
•	Background music per environment
•	Ghost ambient sounds (whispers, growls)
•	Gunfire / hit sounds
•	Boss roar + death effect
________________________________________
3.4 Difficulty Scaling
•	Ghost spawn rate increases over time
•	Boss gains more health each cycle
•	Goggles spawn less frequently in later levels

