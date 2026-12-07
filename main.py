# ============================================================
# main.py - Display layer
#
# Opens the window, handles the keys, and draws the agents.
# This is the ONLY place that chooses the storage and the finder.
#
# Colors:  blue = human,  red = hostile zombie,
#          yellow = neutral zombie,  green = protective zombie
# Keys:    R = restart
#          P = change the share of protective zombies (0%, 10%, 25%, 50%)
#              and restart
# ============================================================

import pygame
import simulation
from storage import InMemoryStore, SQLiteStore
from simulation import Simulation, WIDTH, HEIGHT, FPS, TIME_LIMIT
from neighbors import SerialFinder, ParallelFinder

COLORS = {"hostile": (220, 60, 60),
          "neutral": (230, 200, 60),
          "protective": (80, 220, 80)}
HUMAN_COLOR = (0, 200, 255)
SHARES = [0.0, 0.10, 0.25, 0.50]


def main():
    # ===== CHOOSE THE STORAGE =====
    store = SQLiteStore()          # or InMemoryStore()
    storage_name = "SQLite"

    # ===== CHOOSE THE NEIGHBOR-FINDING MODE =====
    finder = ParallelFinder(workers=4)   # or SerialFinder()
    mode_name = "Parallel, 4 cores"

    sim = Simulation(store, finder)
    sim.new_game()

    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT + 60))
    pygame.display.set_caption("Zombie Simulation - Tokyo Ghoul Alignments")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont(None, 24)
    big_font = pygame.font.SysFont(None, 60)

    running = True
    while running:
        # 1) INPUT
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN and event.key == pygame.K_r:
                sim.new_game()
            if event.type == pygame.KEYDOWN and event.key == pygame.K_p:
                i = SHARES.index(simulation.PROTECTIVE_SHARE) if simulation.PROTECTIVE_SHARE in SHARES else 0
                simulation.PROTECTIVE_SHARE = SHARES[(i + 1) % len(SHARES)]
                sim.new_game()

        # 2) UPDATE
        sim.step()

        # 3) DRAW
        humans = sim.get_humans()
        zombies = sim.get_zombies()
        count = {"hostile": 0, "neutral": 0, "protective": 0}
        for z in zombies:
            count[z.alignment] += 1

        screen.fill((30, 30, 30))
        for h in humans:
            pygame.draw.circle(screen, HUMAN_COLOR, (int(h.x), int(h.y)), 6)
        for z in zombies:
            pygame.draw.circle(screen, COLORS[z.alignment], (int(z.x), int(z.y)), 7)

        # Info bar at the bottom
        pygame.draw.rect(screen, (15, 15, 15), (0, HEIGHT, WIDTH, 60))
        line1 = (f"Humans: {len(humans)}   Hostile: {count['hostile']}   "
                 f"Neutral: {count['neutral']}   Protective: {count['protective']}   "
                 f"Time: {sim.seconds()}/{TIME_LIMIT}s   FPS: {clock.get_fps():.0f}")
        line2 = (f"Protective share: {int(simulation.PROTECTIVE_SHARE * 100)}% (P)   "
                 f"Storage: {storage_name}   Mode: {mode_name}   R = restart")
        screen.blit(font.render(line1, True, (255, 255, 255)), (10, HEIGHT + 10))
        screen.blit(font.render(line2, True, (180, 180, 180)), (10, HEIGHT + 34))

        message = sim.result()
        if message:
            text = big_font.render(message, True, (255, 255, 255))
            screen.blit(text, text.get_rect(center=(WIDTH // 2, HEIGHT // 2)))
            hint = font.render("Press R to restart", True, (200, 200, 200))
            screen.blit(hint, hint.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 45)))

        pygame.display.flip()
        clock.tick(FPS)

    finder.close()  # shut down the worker processes
    pygame.quit()


# Required for multiprocessing on Windows: each worker re-reads this file,
# and this line stops the workers from opening their own game windows.
if __name__ == "__main__":
    main()
