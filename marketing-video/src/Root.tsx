import { Composition, Still } from 'remotion';
import { Cover } from './compositions/Cover';
import { SaidkeepLaunch, SaidkeepVertical } from './compositions/SaidkeepLaunch';
import { Thumbnail } from './compositions/Thumbnail';
import { FPS, T } from './theme';

export const Root: React.FC = () => (
  <>
    <Composition
      id="SaidkeepLaunch"
      component={SaidkeepLaunch}
      durationInFrames={T.end}
      fps={FPS}
      width={1920}
      height={1080}
    />
    <Still id="Thumbnail" component={Thumbnail} width={1920} height={1080} />
    <Composition
      id="SaidkeepVertical"
      component={SaidkeepVertical}
      durationInFrames={T.end}
      fps={FPS}
      width={1080}
      height={1920}
    />
    <Still id="Cover" component={Cover} width={1080} height={1920} />
  </>
);
