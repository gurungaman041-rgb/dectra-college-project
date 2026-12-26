from scipy.stats import binom
n=10
p=0.80
prob_all=binom.pmf(10,n,p)
print("p(all 10 buy)=",prob_all)
prob_max17=binom.cdf(17,n,p)
print("p(at most 7 buy)=", prob_max17)