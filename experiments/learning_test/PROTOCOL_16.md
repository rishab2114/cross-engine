# Learning test 16: does it fit THIS topic, or only name trends?
Asked by the owner on 2 January 2027 ("Redo it then and work properly again"). **Rules fixed before any test topic was scored.** It comes before tests 11–15 at the owner's request.

## The fairer exam
- **Extra hits (primary).** A top 10 partner counts 1 if it is first linked to the topic within five years, **minus the share of the other test topics that it also links to**. A partner that suits every topic earns about nothing.
- **Right topic for the partner.** For one partner, are the topics it really joins placed above those it does not? Popularity of the partner cannot help: every pure popularity rule scores exactly 50.
- **Variety:** share of all top 10 places taken by the 20 commonest partners.

## Practice (1994, 600 training-side topics, `test16/practice_1994.txt`)
| | Extra hits | Hits | Right topic | Top-20 share |
|---|---:|---:|---:|---:|
| Learned (frozen) | 42.0 | 47.5 | 86.1 | 9% |
| **Learned, half** | 40.2 | 43.9 | 84.3 | 4% |
| Learned, full | 34.2 | 36.5 | 84.3 | 2% |
| New model trained on fit only | 33.0 | 35.3 | 85.3 | 2% |
| Best simple rule | 30.5 | 35.5 | 81.8 | 8% |

The new model and the full correction were worse and are dropped. Practice topics were also training topics, so these numbers flatter the learned method.

**Half** = score standardised within its topic, minus half of the partner's average standardised score over 300 training-side comparison topics. No outcome is used for this.

## Test
Cut-offs 2004, 2009, 2014 and 2019, 600 unseen topics each (none locked for test 14), five years ahead. Rivals: 18 simple rules, each as is, half and full corrected (54). Topics are resampled; 97.5% intervals, for two questions.

**A. The frozen learned method finds partners that fit the topic** if it (1) beats all 54 rivals, intervals above zero, and is ahead at every cut-off; (2) is at least 10% above the best.
**B. Half becomes the engine default** only if it (1) keeps at least 95% of the extra hits, lower limit 90%; (2) takes the top-20 share to half or less; (3) beats all 54 rivals as in A.

## Limits
Fit to a topic is still measured by later tags on papers. It does not show that a link is a good idea or why it works. Only people can judge that.

## Running log
- Bug found in practice: the same years were requested twice, so every method scored zero. Fixed; the counter now refuses overlapping years. Test 10 never used overlapping years.
