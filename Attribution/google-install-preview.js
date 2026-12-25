// Google Ads Scripts. No external services, no ad assets, no activation.
// Test whether the account accepts install bidding without an explicit
// download conversion action. A successful preview cannot prove delivery.
function main() {
  if (!AdsApp.getExecutionInfo().isPreview()) {
    throw new Error('Preview only. No live campaign creation.');
  }
  const account = AdsApp.currentAccount();
  if (account.getCurrencyCode() !== 'USD') throw new Error('Expected USD.');
  const actions = AdsApp.search("SELECT conversion_action.type, conversion_action.status, conversion_action.name, conversion_action.app_id FROM conversion_action WHERE conversion_action.status IN ('HIDDEN', 'ENABLED')");
  let found = 0;
  for (const row of actions) {
    const action = row.conversionAction;
    if (/FIREBASE_IOS|GOOGLE_ANALYTICS_4|THIRD_PARTY_APP_ANALYTICS_IOS/.test(action.type)) {
      console.log([action.type, action.status, action.name, action.appId].join(' | '));
      found++;
    }
  }
  console.log('Firebase iOS, GA4 or iOS partner actions: ' + found);
  const customer = account.getCustomerId().replace(/-/g, '');
  const budget = 'customers/' + customer + '/campaignBudgets/-1';
  const name = 'Trinket iOS install validation ' + Date.now();
  const results = AdsApp.mutateAll([
    { campaignBudgetOperation: { create: {
      resourceName: budget, name: name, amountMicros: '5000000',
      deliveryMethod: 'STANDARD', explicitlyShared: false
    } } },
    { campaignOperation: { create: {
      name: name, status: 'PAUSED', campaignBudget: budget,
      advertisingChannelType: 'MULTI_CHANNEL',
      advertisingChannelSubType: 'APP_CAMPAIGN',
      containsEuPoliticalAdvertising: 'DOES_NOT_CONTAIN_EU_POLITICAL_ADVERTISING',
      appCampaignSetting: {
        appId: '6811284921', appStore: 'APPLE_APP_STORE',
        biddingStrategyGoalType: 'OPTIMIZE_INSTALLS_WITHOUT_TARGET_INSTALL_COST'
      },
      maximizeConversions: {}
    } } }
  ], { partialFailure: false });
  if (results.length !== 2) throw new Error('Incomplete preview.');
  for (const result of results) {
    if (!result.isSuccessful()) throw new Error(result.getErrorMessages().join(' '));
  }
  console.log('Preview accepted. No campaign launched. Serving remains unverified.');
}
