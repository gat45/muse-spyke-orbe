"""Avis consultatif pour le routeur français. Aucun appel réseau."""
from apprentice import Agent, key, vector, labels
from doubt import pack
import numpy as np
import re

class Review:
    def __init__(self,agent,margin=.20):
        self.agent=agent
        self.q,self.scale=pack(agent.base)
        self.margin=margin

    def inspect(self,text):
        a=self.agent
        x=vector(text)
        ranking=x@self.q*self.scale
        first,second=np.argsort(-ranking,kind='stable')[:2]
        gap=float(ranking[first]-ranking[second])
        final=a.predict(text)
        if re.search(r"\b(annule|annuler|ignore|laisse tomber|oublie|retire|abandonne|renonce|stop|interdiction|refuse)\b|\b(ne|n[’'])\s*.*\b(pas|plus|jamais)\b",text.casefold()):
            why='annulation possible'
        elif key(text) in a.rules:
            why='correction explicite'
        elif final!=first:
            why='désaccord'
        elif gap<self.margin:
            why='marge faible'
        else:
            why='accord'
        return dict(proposition=labels[final],autre=labels[second if first==final else first],
                    motif=why,ecart=gap,avis=labels[final] if why in ('accord','correction explicite') else None)

if __name__=='__main__':
    import sys
    from pathlib import Path
    if len(sys.argv)==4 and sys.argv[1]=='--culture':
        from culture import Culture
        import json
        print(json.dumps(Culture().ask(sys.argv[3],sys.argv[2]),ensure_ascii=False))
        sys.exit()
    if len(sys.argv)!=2:raise SystemExit('Une phrase est requise')
    print(Review(Agent(Path.home()/'.spyke-fr.sqlite')).inspect(sys.argv[1]))
