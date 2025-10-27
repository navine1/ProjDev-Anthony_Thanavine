from audio_service import play_theme
from state import GameState
from scenes.IntroScene import IntroScene
from scenes.MazeScene import MazeScene
from scenes.RiddleScene import RiddleScene
from scenes.HiddenScene import HiddenScene
from scenes.VictoryScene import VictoryScene
from scenes.GameOverScene import GameOverScene
from scenes.VictoryHorrorScene import VictoryHorrorScene

def main():
    play_theme()
    gs = GameState()

    # Fabrique de scènes
    scene_factory = {
        0: lambda: IntroScene(gs),
        1: lambda: MazeScene(gs),
        2: lambda: RiddleScene(gs),
        3: lambda: HiddenScene(gs),
        4: lambda: VictoryScene(gs),
        5: lambda: GameOverScene(gs),
        6: lambda: VictoryHorrorScene(gs)
    }

    current_idx = None
    current_scene = None

    while True:
        if gs.reload_scene:
            gs.reload_scene = False
            current_scene = scene_factory[gs.scene_index]()
            current_idx = gs.scene_index
        elif current_idx != gs.scene_index or current_scene is None:
            current_idx = gs.scene_index
            current_scene = scene_factory[current_idx]()
        current_scene.run()

if __name__ == "__main__":
    main()
