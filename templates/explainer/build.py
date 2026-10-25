import argparse,asyncio
from pathlib import Path
from framecraft.audio import produce
from framecraft.composition import compose
if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('--offline',action='store_true');args=parser.parse_args()
 root=Path(__file__).resolve().parent
 asyncio.run(produce(root,args.offline))
 compose(root)
